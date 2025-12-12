from flask import Flask, request, jsonify
from flask_cors import CORS
from openai import OpenAI
from flask_sqlalchemy import SQLAlchemy
import os
from datetime import datetime
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

app = Flask(__name__)
CORS(app)

# --- Database Configuration ---
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chat_history.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- Database Models ---
# (Conversation & Feedback models remain the same)
class Conversation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_message = db.Column(db.String(1000), nullable=False)
    bot_response = db.Column(db.String(4000), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('conversation.id'), nullable=False)
    rating = db.Column(db.String(10), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

# --- OpenAI & LangChain Configuration ---
api_key = os.getenv("OPENROUTER_API_KEY")
if not api_key:
    raise ValueError("CRITICAL ERROR: OPENROUTER_API_KEY environment variable not set.")

# This client is for chat, and is already correct
client = OpenAI(api_key=api_key, base_url="https://openrouter.ai/api/v1")

try:
    with open('personality.md', 'r', encoding='utf-8') as f:
        personality_prompt = f.read()
except FileNotFoundError:
    raise FileNotFoundError("CRITICAL ERROR: 'personality.md' file not found.")

# --- Load the Vector Store with the CORRECTED Embedding Function ---
embedding_function = OpenAIEmbeddings(
    model="text-embedding-ada-002",
    openai_api_key=api_key,
    base_url="https://openrouter.ai/api/v1"  # <-- THE CRUCIAL FIX
)
vectorstore = Chroma(persist_directory="chroma_db", embedding_function=embedding_function)

# --- API Endpoints ---
@app.route('/chat', methods=['POST'])
def chat():
    user_message = request.json.get('message')
    # ... (The rest of the chat function is correct and remains the same)
    history = request.json.get('history', [])
    if not user_message: return jsonify({'error': 'No message provided'}), 400

    docs = vectorstore.similarity_search(user_message, k=2)
    context = "\n\n".join([doc.page_content for doc in docs])
    
    rag_prompt = f"""
    {personality_prompt}
    Use the following information from your datapad to answer the Cadet's question. This is your primary source of truth. If the information is not in the datapad, say you do not have that information, then use your general knowledge.
    DATAPAD INFORMATION:
    ---
    {context}
    ---
    """
    MAX_HISTORY_LENGTH = 10
    if len(history) > MAX_HISTORY_LENGTH:
        history = history[-MAX_HISTORY_LENGTH:]
    messages = [{"role": "system", "content": rag_prompt}] + history + [{"role": "user", "content": user_message}]

    try:
        response = client.chat.completions.create(
            model="mistralai/devstral-2512:free",
            messages=messages,
        )
        bot_response = response.choices[0].message.content
        new_entry = Conversation(user_message=user_message, bot_response=bot_response)
        db.session.add(new_entry)
        db.session.commit()
        return jsonify({'response': bot_response, 'conversation_id': new_entry.id})
    except Exception as e:
        print(f"An error occurred in the chat logic: {e}")
        return jsonify({'error': 'Comms are down, Cadet...'}), 500

# The /feedback route remains the same
@app.route('/feedback', methods=['POST'])
def feedback():
    # ... (This function is correct and remains the same)
    data = request.json
    conversation_id = data.get('conversation_id')
    rating = data.get('rating')
    if not conversation_id or not rating: return jsonify({'status': 'error', 'message': 'Missing data'}), 400
    conversation = Conversation.query.get(conversation_id)
    if not conversation: return jsonify({'status': 'error', 'message': 'Conversation not found'}), 404
    new_feedback = Feedback(conversation_id=conversation_id, rating=rating)
    db.session.add(new_feedback)
    db.session.commit()
    return jsonify({'status': 'success'})

# --- Application Runner ---
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(port=5000, debug=True)