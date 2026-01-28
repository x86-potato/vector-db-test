import chromadb
from chromadb.utils import embedding_functions
import json
import lexer
import os
import llm as llm
import requests
import config as config
import transcript as transcript
import sqlite3

client = chromadb.PersistentClient(path="./vector_db")


llm_client = llm.LLMClient()

embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name=config.PATH_TO_LOCAL_EMBEDDING_MODEL
)

collection = client.get_or_create_collection(
    name="youtube_engine",
    embedding_function=embedding_fn,
    metadata={"hnsw:space": "cosine"}  # or "l2", "ip"
)

def extract_doc(chunk_text, video_id="", creator_id="", chunk_index=0):
    prompt_claims = f"""
    Extract explicit claims from the following transcript chunk.
    For each claim, provide a negativity score from 0 (neutral/positive) to 1 (very negative).
    Output as a JSON array of objects: [{{"text": "...", "negativity": 0.0}}, ...]
    
    Transcript chunk:
    {chunk_text}
    
    Output only JSON.
    """
    claims_json = "[]"
    response = llm_client.prompt(
        text=prompt_claims,
        max_tokens=500,
        temperature=0
    )
    try:
        claims_json = response.strip()
        claims = json.loads(claims_json)
    except json.JSONDecodeError:
        # fallback empty
        claims = []

    summary = ""
    prompt_summary = f"""
        Summarize the following transcript chunk in one concise sentence
        focusing on potential brand risk or political content.
        Transcript chunk:
        {chunk_text}
        """
    summary = llm_client.prompt(
        text=prompt_summary,
        max_tokens=60,
        temperature=0
    ).strip()

    structured_doc = {
        "video_id": video_id,
        "creator_id": creator_id,
        "chunk_index": chunk_index,
        "claims": claims,
        "summary": summary,
        "text_length": len(chunk_text)
    }

    print(f"Summary: {summary}")
    return structured_doc    

def insert_transcript(video_id, creator_id):

    chunks = lexer.get_tokens(f"transcripts/{video_id}.txt")
    
    for i, chunk in enumerate(chunks):

        claims = extract_doc(chunk, video_id=video_id, creator_id=creator_id, chunk_index=i + 1)  # returns list of {"text": "...", "negativity": float}
        
        structured_doc = {
            "video_id": video_id,
            "creator_id": creator_id,
            "chunk_index": i + 1,
            "claims": claims.get("claims", []),
            "summary": claims.get("summary", ""),  
            "text_length": len(chunk)
        }
        
        doc_id = f"{video_id}_chunk_{i+1}"
        
        doc_json = json.dumps(structured_doc)
        
        collection.add(
            documents=[doc_json],
            metadatas=[{"video_id": video_id, "creator_id": creator_id}],
            ids=[doc_id]
        )

def fetch_videos(video_ids):
    url = "https://www.googleapis.com/youtube/v3/videos"
    params = {
        "part": "snippet,contentDetails,statistics",
        "id": ",".join(video_ids),
        "key": config.API_KEY
    }
    r = requests.get(url, params=params)
    r.raise_for_status()
    return r.json()["items"]

def reset():
    all_ids = collection.get()["ids"]
    if all_ids:
        collection.delete(ids=all_ids)

    # Also delete db
    if os.path.exists("database.db"):
        os.remove("database.db")


def start():
    #reset()

    con = sqlite3.connect("database.db")

    with open("schema.sql") as f:
        #check if schema exists
        if(con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='videos';").fetchone() is None):
            con.executescript(f.read())
    con.commit()

    video_ids = config.VIDEO_IDS
    videos = fetch_videos(video_ids)

    print(f"Fetched {len(videos)} videos")

    for video in videos:
        snippet = video["snippet"]
        details = video["contentDetails"]
        stats = video.get("statistics", {})

        if (con.execute("SELECT COUNT(*) FROM videos WHERE video_id = ?", (video["id"],)).fetchone()[0] > 0):
            continue  # already processed

        print(f"Processing: {snippet['title']}")


        creator_id = snippet["channelId"]
        title = snippet["title"]
        description = snippet["description"]
        upload_date = snippet["publishedAt"]
        views = int(stats.get("viewCount", 0))
        likes = int(stats.get("likeCount", 0))

        cur = con.cursor()
        cur.execute("""
            INSERT INTO videos (video_id, creator_id, title, description, views, likes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (video["id"], creator_id, title, description, views, likes))

        cur.execute("""INSERT OR IGNORE INTO creators (creator_id, name, channel_url)
                       VALUES (?, ?, ?)""",
                    (creator_id, snippet["channelTitle"],
                     f"https://www.youtube.com/channel/{creator_id}"))

        con.commit()

        transcript.save_transcript(video["id"], "transcripts")
        insert_transcript(video["id"], creator_id)


        




if __name__ == "__main__":
    start()
    print(f"Collection size: {collection.count()} items\n")
    
    while True:
        query = input("\nEnter your question (or 'exit' to quit): ").strip()
        if query.lower() == 'exit':
            break
        if not query:
            print("Empty query, skipping.")
            continue

        print(f"\nProcessing query: {query}")

        prompt = f"""Extract 5-8 semantic search terms optimized for transcript chunk retrieval.
            RULES:
            - Focus on NOUNS, ENTITIES, and CONCEPTS (not questions)
            - Include synonyms and related terms
            - Use natural spoken language (transcripts are conversational)
            - Avoid stop words, keep phrases 1-3 words max
            - Think: "What exact words/phrases would appear in the transcript?"

            Question: {query}

            GOOD examples:
            - "brand safety issues" → ["controversial", "offensive content", "brand risk", "advertiser friendly", "problematic statements", "sensitive topics"]
            - "political content?" → ["politics", "election", "government", "policy", "partisan", "political views", "campaign"]
            - "Does creator curse?" → ["profanity", "swearing", "curse words", "explicit language", "vulgar", "f-word", "inappropriate language"]

            BAD examples (too abstract):
            - ["does", "the", "video", "contain", "issues"] 
            - ["analyze brand safety"] 

            Extract keywords for: {query}

            Output ONLY valid JSON array: ["term1", "term2", ...]"""
        try:
            response = llm_client.prompt(
                text=prompt,
                max_tokens=1000,
                temperature=0.45,
                stop=["]"],
            )
            
            
            print("\nLLM generated search terms:")
            print(response)
            
            results = collection.query(
                query_texts=[response],  
                n_results=3
            )

            print("\nTop retrieved transcript chunks:")
            context_claims = []
            for doc_json, meta in zip(results['documents'][0], results['metadatas'][0]):
                try:
                    doc = json.loads(doc_json)
                    creator = doc.get("creator_id", "unknown")
                    video = doc.get("video_id", "unknown")
                    for claim in doc.get("claims", []):
                        context_claims.append(f"[Creator: {creator}, Video: {video}] {claim['text']} (negativity={claim['negativity']})")
                    print (f"- Creator: {creator}, Video: {video}, Claims: {len(doc.get('claims', []))}")
                except json.JSONDecodeError:
                    continue

            context_text = "\n---\n".join(context_claims)

            if(context_text.strip() == ""):
                print("No relevant transcript chunks found.")
                continue
            response_prompt = f"""You are analyzing transcript excerpts for brand-safety review.
                Rules:
                - Only use information explicitly present in the transcript.
                - You may provide claims, their negativity score if needed.
                - Do not speculate.
                - Provide a single final answer.

                Transcript claims:
                {context_text}

                Question:
                {query}

                Final answer:"""

            response2 = llm_client.prompt(
                text=response_prompt,
                max_tokens=1000,
                temperature=0.2,
                stop=None,
            )

            print("\nFinal answer:")
            print(response2)


            
        except Exception as e:
            print("Generation error:", str(e))

