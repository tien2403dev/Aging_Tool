from datetime import datetime
from pathlib import Path
from typing import Union

from database.connection import create_connection


SCHEMA_VERSION = 1


CREATE_SCHEMA_VERSION_TABLE = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL,
    description TEXT NOT NULL
)
"""


CREATE_PRIME_DATA_TABLE = """
CREATE TABLE IF NOT EXISTS prime_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    DATE TEXT NOT NULL
        CHECK (
            length(DATE) = 8
            AND DATE NOT GLOB '*[^0-9]*'
        ),

    TIME TEXT NOT NULL
        CHECK (
            length(TIME) = 8
            AND TIME GLOB '[0-2][0-9]:[0-5][0-9]:[0-5][0-9]'
            AND CAST(substr(TIME, 1, 2) AS INTEGER) BETWEEN 0 AND 23
        ),

    PARTNO TEXT NOT NULL,

    LOTNO TEXT,

    INTERFACE TEXT,

    RESULT TEXT NOT NULL
        CHECK (RESULT IN ('PASS', 'FAIL')),

    SCRAPCODE TEXT,

    QTY INTEGER NOT NULL DEFAULT 1
        CHECK (
            typeof(QTY) = 'integer'
            AND QTY = 1
        ),

    EQP TEXT NOT NULL
        CHECK (length(EQP) = 7),

    Chamber INTEGER NOT NULL
        CHECK (Chamber IN (1, 2)),

    Slot INTEGER NOT NULL
        CHECK (
            typeof(Slot) = 'integer'
            AND Slot BETWEEN 1 AND 240
        ),

    MODEL TEXT NOT NULL
        CHECK (length(MODEL) = 5),

    CHECK (
        (
            Slot BETWEEN 1 AND 120
            AND Chamber = 1
        )
        OR
        (
            Slot BETWEEN 121 AND 240
            AND Chamber = 2
        )
    )
)
"""


CREATE_CUM_DATA_TABLE = """
CREATE TABLE IF NOT EXISTS cum_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    DATE TEXT NOT NULL
        CHECK (
            length(DATE) = 8
            AND DATE NOT GLOB '*[^0-9]*'
        ),

    TIME TEXT NOT NULL
        CHECK (
            length(TIME) = 8
            AND TIME GLOB '[0-2][0-9]:[0-5][0-9]:[0-5][0-9]'
            AND CAST(substr(TIME, 1, 2) AS INTEGER) BETWEEN 0 AND 23
        ),

    LOTID TEXT,

    PRODUCT TEXT NOT NULL,

    EQPID TEXT NOT NULL,

    INQTY INTEGER NOT NULL
        CHECK (
            typeof(INQTY) = 'integer'
            AND INQTY >= 0
        ),

    OUTQTY INTEGER NOT NULL
        CHECK (
            typeof(OUTQTY) = 'integer'
            AND OUTQTY >= 0
        ),

    FAILQTY INTEGER NOT NULL
        CHECK (
            typeof(FAILQTY) = 'integer'
            AND FAILQTY >= 0
        ),

    YIELD REAL NOT NULL
        CHECK (
            typeof(YIELD) IN ('integer', 'real')
        ),

    SCRAP TEXT NOT NULL DEFAULT '',

    MODEL TEXT NOT NULL
        CHECK (length(MODEL) = 5)
)
"""


CREATE_CUM_SCRAP_DETAIL_TABLE = """
CREATE TABLE IF NOT EXISTS cum_scrap_detail (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    cum_data_id INTEGER NOT NULL,

    scrap_code TEXT NOT NULL
        CHECK (
            length(scrap_code) = 4
            AND scrap_code NOT GLOB '*[^0-9]*'
        ),

    qty INTEGER NOT NULL
        CHECK (
            typeof(qty) = 'integer'
            AND qty BETWEEN 1 AND 99
        ),

    FOREIGN KEY (cum_data_id)
        REFERENCES cum_data(id)
        ON DELETE CASCADE,

    UNIQUE (
        cum_data_id,
        scrap_code
    )
)
"""
CREATE_IMPORT_LOCK_TABLE = """
CREATE TABLE IF NOT EXISTS import_lock (
    lock_name TEXT PRIMARY KEY
        CHECK (lock_name = 'GLOBAL_IMPORT_LOCK'),

    batch_id TEXT NOT NULL,

    import_type TEXT NOT NULL
        CHECK (import_type IN ('PRIME', 'CUM')),

    file_name TEXT NOT NULL,

    machine_name TEXT NOT NULL,

    windows_user TEXT NOT NULL,

    process_id INTEGER NOT NULL,

    acquired_at TEXT NOT NULL,

    heartbeat_at TEXT NOT NULL,

    expires_at TEXT NOT NULL
)
"""

CREATE_INDEXES = (
    """
    CREATE INDEX IF NOT EXISTS idx_prime_data_date
    ON prime_data (DATE)
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_cum_data_date
    ON cum_data (DATE)
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_cum_scrap_detail_code
    ON cum_scrap_detail (
        scrap_code,
        cum_data_id
    )
    """,
)


def initialize_database(
    database_path: Union[str, Path],
) -> None:
    """
    Tạo database và các bảng nếu chưa tồn tại.

    Hàm có thể được gọi lại nhiều lần mà không xóa dữ liệu cũ.
    """

    connection = create_connection(database_path)

    try:
        # Khóa ghi trước khi thay đổi schema.
        connection.execute("BEGIN IMMEDIATE")

        connection.execute(
            CREATE_SCHEMA_VERSION_TABLE
        )

        connection.execute(
            CREATE_PRIME_DATA_TABLE
        )

        connection.execute(
            CREATE_CUM_DATA_TABLE
        )

        connection.execute(
            CREATE_CUM_SCRAP_DETAIL_TABLE
        )
        connection.execute(
            CREATE_IMPORT_LOCK_TABLE
        )

        for sql in CREATE_INDEXES:
            connection.execute(sql)

        connection.execute(
            """
            INSERT OR IGNORE INTO schema_version (
                version,
                applied_at,
                description
            )
            VALUES (?, ?, ?)
            """,
            (
                SCHEMA_VERSION,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                (
                    "Initial schema: prime_data, "
                    "cum_data and cum_scrap_detail"
                ),
            ),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()