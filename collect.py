"""Fetch the local demo catalogue with an atomic SQLite page checkpoint."""
from contextlib import closing
from html.parser import HTMLParser
from pathlib import Path
import sqlite3
from urllib.request import urlopen

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows=[]
        self.current=None
        self.text=[]
        self.has_next=False

    def handle_starttag(self,tag,pairs):
        attrs=dict(pairs)
        if tag=="li" and "data-id" in attrs:
            self.current=attrs["data-id"]
            self.text=[]
        elif tag=="a" and attrs.get("rel")=="next":
            self.has_next=True

    def handle_data(self,text):
        if self.current is not None:
            self.text.append(text)

    def handle_endtag(self,tag):
        if tag=="li" and self.current is not None:
            self.rows.append((self.current,"".join(self.text).strip()))
            self.current=None

def collect(port,database):
    processed=[]
    with closing(sqlite3.connect(database)) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS books(id TEXT PRIMARY KEY,title TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS checkpoint(id INT PRIMARY KEY,next_page INT);
            INSERT OR IGNORE INTO checkpoint VALUES(1,1);
        """)
        for _ in range(100):
            page_number=db.execute("SELECT next_page FROM checkpoint WHERE id=1").fetchone()[0]
            if page_number is None:
                break
            with urlopen(f"http://127.0.0.1:{port}/books?page={page_number}",timeout=3) as response:
                document=response.read().decode("utf-8")
            page=Page()
            page.feed(document)
            if not page.rows or any(not key or not title for key,title in page.rows):
                raise ValueError("Missing book ID or title")
            with db:
                changed=db.execute("UPDATE checkpoint SET next_page=? WHERE id=1 AND next_page=?",
                    (page_number+1 if page.has_next else None,page_number))
                if changed.rowcount:
                    db.executemany("INSERT OR IGNORE INTO books VALUES(?,?)",page.rows)
                    processed.append(page_number)
        else:
            raise ValueError("Demo exceeded 100 pages")
    return processed

if __name__=="__main__":
    from argparse import ArgumentParser
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=18411)
    parser.add_argument("--db",type=Path,default=Path("books.sqlite"))
    args=parser.parse_args()
    print("Processed pages",collect(args.port,args.db))
