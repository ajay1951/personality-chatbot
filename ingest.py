import os
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

print("--- Starting knowledge base ingestion ---")

api_key = os.getenv("OPENROUTER_API_KEY")
if not api_key:
    raise ValueError("CRITICAL ERROR: OPENROUTER_API_KEY not found. Please set it in your terminal.")

print("Successfully found API key.")

# 1. Load the document
try:
    loader = TextLoader('knowledge_base.txt', encoding='utf-8')
    documents = loader.load()
    print(f"Loaded {len(documents)} document(s).")
except Exception as e:
    raise FileNotFoundError(f"Could not load knowledge_base.txt. Error: {e}")

# 2. Split the document
text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
texts = text_splitter.split_documents(documents)
print(f"Split document into {len(texts)} chunks.")

# 3. Create the embedding model, telling it explicitly to use OpenRouter's URL
embeddings = OpenAIEmbeddings(
    model="text-embedding-ada-002",
    openai_api_key=api_key,
    base_url="https://openrouter.ai/api/v1"  # <-- THE CRUCIAL FIX
)
print("Embedding model configured for OpenRouter.")

# 4. Create the ChromaDB vector store
db_directory = 'chroma_db'
print(f"Creating vector store...")
try:
    vectorstore = Chroma.from_documents(
        documents=texts, 
        embedding=embeddings, 
        persist_directory=db_directory
    )
    print(f"--- Ingestion Complete! ---")
    print(f"Vector store successfully created in '{db_directory}'.")
except Exception as e:
    print(f"An error occurred during vector store creation: {e}")