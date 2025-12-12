document.addEventListener('DOMContentLoaded', () => {
    const chatWindow = document.getElementById('chat-window');
    const chatForm = document.getElementById('chat-form');
    const userInput = document.getElementById('user-input');
    const clearChatBtn = document.getElementById('clear-chat-btn');
    const typingIndicator = document.getElementById('typing-indicator'); 

    let conversationHistory = [];

    const addMessage = (sender, message = '', conversationId = null) => {
        const messageElement = document.createElement('div');
        messageElement.classList.add('message', `${sender}-message`);
        const contentElement = document.createElement('div');
        contentElement.classList.add('content');
        messageElement.appendChild(contentElement);

        if (sender === 'bot') {
            contentElement.innerHTML = marked.parse(message);
            
            // --- THIS IS THE CORRECTED CODE ---
            contentElement.querySelectorAll('pre code').forEach((block) => {
                hljs.highlightElement(block);
            });
            // --- END OF CORRECTION ---

            if (conversationId) {
                addFeedbackButtons(messageElement, conversationId);
            }
        } else {
            contentElement.innerText = message;
        }

        chatWindow.appendChild(messageElement);
        chatWindow.scrollTop = chatWindow.scrollHeight;
    };

    const addFeedbackButtons = (messageElement, conversationId) => {
        const feedbackContainer = document.createElement('div');
        feedbackContainer.className = 'feedback-buttons';
        const thumbUp = document.createElement('button');
        thumbUp.className = 'feedback-btn';
        thumbUp.innerHTML = '👍';
        thumbUp.onclick = () => sendFeedback(conversationId, 'good', feedbackContainer);
        const thumbDown = document.createElement('button');
        thumbDown.className = 'feedback-btn';
        thumbDown.innerHTML = '👎';
        thumbDown.onclick = () => sendFeedback(conversationId, 'bad', feedbackContainer);
        feedbackContainer.appendChild(thumbUp);
        feedbackContainer.appendChild(thumbDown);
        messageElement.appendChild(feedbackContainer);
    };

    const sendFeedback = async (conversation_id, rating, container) => {
        try {
            await fetch('http://127.0.0.1:5000/feedback', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ conversation_id, rating })
            });
            container.innerHTML = '<span>Thank you!</span>';
        } catch (error) {
            console.error('Error sending feedback:', error);
        }
    };

    const saveHistory = () => localStorage.setItem('chatHistory', JSON.stringify(conversationHistory));
    const loadHistory = () => {
        chatWindow.innerHTML = '';
        chatWindow.appendChild(typingIndicator); 
        const savedHistory = localStorage.getItem('chatHistory');
        if (savedHistory) {
            conversationHistory = JSON.parse(savedHistory);
            conversationHistory.forEach(item => addMessage(item.role === 'user' ? 'user' : 'bot', item.content, item.conversation_id));
        }
    };

    const clearChat = () => {
        conversationHistory = [];
        localStorage.removeItem('chatHistory');
        loadHistory();
    };

    const handleSendMessage = async (event) => {
        event.preventDefault();
        const message = userInput.value.trim();
        if (message === '') return;

        addMessage('user', message);
        conversationHistory.push({ role: 'user', content: message });
        saveHistory();
        userInput.value = '';

        typingIndicator.style.display = 'flex';
        chatWindow.scrollTop = chatWindow.scrollHeight;

        try {
            const response = await fetch('http://127.0.0.1:5000/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: message, history: conversationHistory })
            });
            if (!response.ok) throw new Error(`Server error: ${response.statusText}`);
            
            const data = await response.json();
            
            if (data.error) throw new Error(data.error);

            addMessage('bot', data.response, data.conversation_id);
            const lastMessage = conversationHistory[conversationHistory.length - 1];
            if (lastMessage.role === 'user') {
                 conversationHistory.push({ role: 'assistant', content: data.response, conversation_id: data.conversation_id });
            }
            saveHistory();

        } catch (error) {
            console.error('Error in handleSendMessage:', error);
            addMessage('bot', 'Connection to the bridge was lost.');
        } finally {
            typingIndicator.style.display = 'none';
        }
    };

    clearChatBtn.addEventListener('click', clearChat);
    chatForm.addEventListener('submit', handleSendMessage);
    loadHistory();
});