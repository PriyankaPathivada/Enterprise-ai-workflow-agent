import os

import psycopg2
from dotenv import load_dotenv


load_dotenv()


def get_connection():

    connection = psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        sslmode=os.getenv("DB_SSLMODE", "prefer"),
        connect_timeout=10
    )

    return connection

def create_inventory_table():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS asset_inventory (
            id SERIAL PRIMARY KEY,
            asset_type TEXT UNIQUE NOT NULL,
            available_quantity INTEGER NOT NULL CHECK (available_quantity >= 0),
            unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0)
        )
    """)

    connection.commit()

    cursor.close()
    connection.close()

def seed_inventory():

    connection = get_connection()
    cursor = connection.cursor()

    inventory_data = [
        ("Laptop", 15, 1000),
        ("Monitor", 20, 250),
        ("Keyboard", 40, 50),
        ("Mouse", 50, 25),
        ("Headset", 30, 75)
    ]

    cursor.executemany("""
        INSERT INTO asset_inventory (
            asset_type,
            available_quantity,
            unit_price
        )
        VALUES (%s, %s, %s)
        ON CONFLICT (asset_type) DO NOTHING
    """, inventory_data)

    connection.commit()

    cursor.close()
    connection.close()

def create_budget_table():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS department_budgets (
            id SERIAL PRIMARY KEY,
            department TEXT UNIQUE NOT NULL,
            available_budget NUMERIC(12, 2)
                NOT NULL CHECK (available_budget >= 0)
        )
    """)

    connection.commit()

    cursor.close()
    connection.close()

def seed_budgets():

    connection = get_connection()
    cursor = connection.cursor()

    budget_data = [
        ("Engineering", 10000),
        ("Finance", 8000),
        ("HR", 5000),
        ("Operations", 7000),
        ("IT", 12000)
    ]

    cursor.executemany("""
        INSERT INTO department_budgets (
            department,
            available_budget
        )
        VALUES (%s, %s)
        ON CONFLICT (department) DO NOTHING
    """, budget_data)

    connection.commit()

    cursor.close()
    connection.close()


def create_table():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS asset_requests (
            id SERIAL PRIMARY KEY,
            employee_name TEXT NOT NULL,
            department TEXT NOT NULL,
            asset_type TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK (quantity > 0),
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'RECEIVED',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()

    cursor.close()
    connection.close()


def save_asset_request(request):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO asset_requests (
            employee_name,
            department,
            asset_type,
            quantity,
            reason,
            status
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
    """, (
        request.employee_name,
        request.department,
        request.asset_type,
        request.quantity,
        request.reason,
        "RECEIVED"
    ))

    request_id = cursor.fetchone()[0]

    connection.commit()

    cursor.close()
    connection.close()

    return request_id

def create_approval_tables():

    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:

                # Extend existing asset_requests table
                cursor.execute("""
                    ALTER TABLE asset_requests
                    ADD COLUMN IF NOT EXISTS estimated_cost
                    NUMERIC(12, 2)
                """)

                cursor.execute("""
                    ALTER TABLE asset_requests
                    ADD COLUMN IF NOT EXISTS ai_eligible
                    BOOLEAN
                """)

                cursor.execute("""
                    ALTER TABLE asset_requests
                    ADD COLUMN IF NOT EXISTS approver_id
                    TEXT
                """)

                # Create approval audit history table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS approval_history (
                        id SERIAL PRIMARY KEY,

                        request_id INTEGER NOT NULL
                            REFERENCES asset_requests(id),

                        approver_id TEXT NOT NULL,

                        decision TEXT NOT NULL
                            CHECK (
                                decision IN (
                                    'APPROVED',
                                    'REJECTED'
                                )
                            ),

                        comments TEXT,

                        decided_at TIMESTAMP
                            DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Add status validation
                cursor.execute("""
                    ALTER TABLE asset_requests
                    DROP CONSTRAINT IF EXISTS
                    asset_requests_status_check
                """)

                cursor.execute("""
                    ALTER TABLE asset_requests
                    ADD CONSTRAINT asset_requests_status_check
                    CHECK (
                        status IN (
                            'RECEIVED',
                            'PENDING_APPROVAL',
                            'APPROVED',
                            'REJECTED',
                            'PROVISIONED',
                            'FAILED'
                        )
                    )
                """)

    finally:
        connection.close()

def get_pending_requests():

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    id,
                    employee_name,
                    department,
                    asset_type,
                    quantity,
                    reason,
                    status,
                    estimated_cost,
                    ai_eligible,
                    approver_id
                FROM asset_requests
                WHERE status = 'PENDING_APPROVAL'
                ORDER BY id
            """)

            rows = cursor.fetchall()

            columns = [
                "id",
                "employee_name",
                "department",
                "asset_type",
                "quantity",
                "reason",
                "status",
                "estimated_cost",
                "ai_eligible",
                "approver_id"
            ]

            return [
                dict(zip(columns, row))
                for row in rows
            ]

    finally:
        connection.close()