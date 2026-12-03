import sqlite3
import unittest
from document_backup_state import TABLES, backup_fingerprint

class DocumentBackupStateTest(unittest.TestCase):
    def database(self):
        db=sqlite3.connect(':memory:');self.addCleanup(db.close)
        for table in TABLES:
            db.execute('CREATE TABLE "'+table+'" (id TEXT, value TEXT, active INTEGER)')
            db.executemany('INSERT INTO "'+table+'" VALUES (?,?,?)', [('b','Second',0),('a','First',1)])
        return db

    def test_record_order_does_not_change_restore_result(self):
        db=self.database();before=backup_fingerprint(db)
        db.execute('DELETE FROM recipes')
        db.executemany('INSERT INTO recipes VALUES (?,?,?)',[('a','First',1),('b','Second',0)])
        self.assertEqual(backup_fingerprint(db),before)

    def test_every_exported_table_and_field_affects_the_fingerprint(self):
        db=self.database();before=backup_fingerprint(db)
        for table in TABLES:
            for field,value in [('value','changed'),('active',2),('id','different')]:
                db.execute('SAVEPOINT change')
                db.execute('UPDATE "'+table+'" SET '+field+'=? WHERE id=?',(value,'a'))
                self.assertNotEqual(backup_fingerprint(db),before,(table,field))
                db.execute('ROLLBACK TO change');db.execute('RELEASE change')

    def test_missing_table_is_not_treated_as_empty(self):
        db=self.database();db.execute('DROP TABLE pantry')
        with self.assertRaises(ValueError):backup_fingerprint(db)
