from nomic import atlas
import psycopg2
import numpy as np

# Meta-parameters
MAX_ROWS = 10000  # Start small to test. Nomic Free tier has limits (usually 1M points).


def create_nomic_map():
    # 1. Fetch Data
    # We need the Vector AND the Content (to verify business insights)
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    sql = f"""
        SELECT id, content_text, {VECTOR_COL} 
        FROM {TABLE_NAME} 
        LIMIT {MAX_ROWS};
    """
    cur.execute(sql)
    results = cur.fetchall()

    # 2. Format Data for Nomic
    # Nomic expects a list of dicts for metadata, and a numpy array for vectors
    ids = []
    metadata = []
    vectors = []

    for row in results:
        row_id, text, vec = row
        ids.append(str(row_id))
        # Truncate text for UI readability, keep full text in metadata if needed
        metadata.append({"text_snippet": text[:200], "id": row_id})

        # pgvector returns a list or string representation; convert to numpy float
        # If pgvector returns a string '[0.1, ...]', you might need json.loads or string parsing
        vectors.append(np.array(vec, dtype=np.float32))

    vectors_np = np.array(vectors)

    print(f"Uploading {len(vectors)} vectors to Nomic Atlas...")

    # 3. Create Map
    dataset = atlas.map_data(
        data=metadata,
        embeddings=vectors_np,
        identifier="my-rag-dataset-v1",
        description="Exploratory analysis of RAG embeddings",
        id_field="id",
        topic_model=True,  # This clusters topics automatically
    )

    print(f"Map created! View at: {dataset.map_link}")


if __name__ == "__main__":
    create_nomic_map()
