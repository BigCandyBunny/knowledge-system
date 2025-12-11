import psycopg2
import os

# Configuration (Replace with your Docker/Env credentials)
DB_CONFIG = {
    "dbname": "your_db_name",
    "user": "your_user",
    "password": "your_password",
    "host": "localhost",
    "port": "5432",
}
TABLE_NAME = "embeddings"  # Replace with your actual table name
VECTOR_COL = "embedding"  # Replace with your vector column name


def get_db_metrics():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()

        # 1. Get total row count
        cur.execute(f"SELECT count(*) FROM {TABLE_NAME};")
        row_count = cur.fetchone()[0]

        # 2. Get total table size (Data + Index)
        query_size = f"SELECT pg_size_pretty(pg_total_relation_size('{TABLE_NAME}'));"
        cur.execute(query_size)
        table_size = cur.fetchone()[0]

        # 3. Get Vector Dimensions (to ensure consistency)
        # Assumes pgvector format [1,2,3...]
        cur.execute(f"SELECT vector_dims({VECTOR_COL}) FROM {TABLE_NAME} LIMIT 1;")
        dims = cur.fetchone()
        dimensions = dims[0] if dims else "N/A"

        # 4. Estimate Index Size specifically (optional but useful for HNSW)
        query_index_size = f"SELECT pg_size_pretty(pg_indexes_size('{TABLE_NAME}'));"
        cur.execute(query_index_size)
        index_size = cur.fetchone()[0]

        print(f"--- DB Metrics for '{TABLE_NAME}' ---")
        print(f"Total Rows:       {row_count:,}")
        print(f"Dimensions:       {dimensions}")
        print(f"Total Size (Disk):{table_size}")
        print(f"Index Size:       {index_size}")

        return {"rows": row_count, "dims": dimensions, "size_str": table_size}

    except Exception as e:
        print(f"Error connecting to DB: {e}")
    finally:
        if "cur" in locals():
            cur.close()
        if "conn" in locals():
            conn.close()


if __name__ == "__main__":
    metrics = get_db_metrics()
