from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.error import HTTPError
import sqlite3
from collect import collect
from demo_site import server

with TemporaryDirectory() as temp, server(port=0,fail_once=2) as http:
    database=Path(temp)/"book.sqlite"
    worker=Thread(target=http.serve_forever,daemon=True)
    worker.start()
    try:
        try:
            collect(http.server_port,database)
        except HTTPError as error:
            assert error.code==503
        else:
            raise AssertionError("Demo interruption missing")
        with closing(sqlite3.connect(database)) as db:
            assert db.execute("SELECT next_page FROM checkpoint").fetchone()==(2,)
        assert collect(http.server_port,database)==[2,3]
        assert collect(http.server_port,database)==[]
        with closing(sqlite3.connect(database)) as db:
            assert db.execute("SELECT id FROM books ORDER BY id").fetchall()==[("B1",),("B2",),("B3",),("B4",)]
    finally:
        http.shutdown()
        worker.join()
print("PASS: 503 on page 2, resumed at page 2, four unique books, completed replay did no work")
