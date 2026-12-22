try:
    import pymysql

    # Django 4.2 exige mysqlclient >= 1.4.3; compatibiliza PyMySQL como MySQLdb
    pymysql.version_info = (2, 2, 1, "final", 0)
    pymysql.install_as_MySQLdb()
except ImportError:
    pass
