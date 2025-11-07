// Check if user is logged in
document.addEventListener('DOMContentLoaded', function() {
    console.log('Dashboard loaded');
    
    // Check authentication
    const currentUser = localStorage.getItem('currentUser') || sessionStorage.getItem('currentUser');
    
    if (!currentUser) {
        // Redirect to login if not authenticated
        window.location.href = 'index.html';
        return;
    }

    let user;
    try {
        user = JSON.parse(currentUser);
    } catch (e) {
        console.error('Error parsing user data:', e);
        window.location.href = 'index.html';
        return;
    }

    // Display user info
    const userNameEl = document.getElementById('userName');
    const userAvatarEl = document.getElementById('userAvatar');

    if (userNameEl) userNameEl.textContent = user.name || 'User';
    if (userAvatarEl) {
        const initials = (user.name || 'U').split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
        userAvatarEl.textContent = initials;
    }

    // Chat functionality
    const chatForm = document.getElementById('chatForm');
    const messageInput = document.getElementById('messageInput');
    const chatContainer = document.getElementById('chatContainer');
    const sendBtn = document.getElementById('sendBtn');
    const logoutBtn = document.getElementById('logoutBtn');
    const newChatBtn = document.getElementById('newChatBtn');
    const chatBubblesContainer = document.getElementById('chatBubblesContainer');
    const providerSelect = document.getElementById('providerSelect');

    const API_BASE_URL = localStorage.getItem('apiBaseUrl') || 'http://localhost:8000';
    const defaultProvider = localStorage.getItem('defaultProvider') || 'openai';

    const userId = (user.email || user.name || 'user').replace(/[^a-zA-Z0-9_-]/g, '_').toLowerCase();
    const chatStorageKey = `chatHistory:${userId}`;

    if (providerSelect) {
        if ([...providerSelect.options].some(option => option.value === defaultProvider)) {
            providerSelect.value = defaultProvider;
        }
        providerSelect.addEventListener('change', () => {
            localStorage.setItem('defaultProvider', providerSelect.value);
        });
    }

    let chatHistory = [];
    try {
        const storedChats = localStorage.getItem(chatStorageKey);
        if (storedChats) {
            chatHistory = JSON.parse(storedChats);
        }
    } catch (e) {
        console.error('Error reading chat history:', e);
        chatHistory = [];
    }
    let currentChatId = null;

    // Helper function to save chats to localStorage
    function saveChatsToStorage() {
        try {
            localStorage.setItem(chatStorageKey, JSON.stringify(chatHistory));
        } catch (e) {
            console.error('Error saving chats to localStorage:', e);
            // If storage is full, try to clear old chats
            if (e.name === 'QuotaExceededError') {
                alert('Storage is full. Please clear some old chats.');
            }
        }
    }

    // Create chat bubble
    function createChatBubble(chat) {
        const bubble = document.createElement('div');
        bubble.className = 'chat-bubble';
        bubble.dataset.chatId = chat.id;
        
        const title = document.createElement('div');
        title.className = 'chat-bubble-title';
        const firstMessage = chat.messages.find(m => m?.content);
        if (firstMessage && firstMessage.content) {
            const truncated = firstMessage.content.trim().substring(0, 24);
            title.textContent = truncated + (firstMessage.content.length > 24 ? '…' : '');
        } else {
            title.textContent = 'New Chat';
        }
        
        const preview = document.createElement('div');
        preview.className = 'chat-bubble-preview';
        const lastMessage = [...chat.messages].reverse().find(m => m?.content);
        if (lastMessage && lastMessage.content) {
            const truncatedPreview = lastMessage.content.trim().substring(0, 36);
            preview.textContent = truncatedPreview + (lastMessage.content.length > 36 ? '…' : '');
        } else {
            preview.textContent = '';
        }
        
        const time = document.createElement('div');
        time.className = 'chat-bubble-time';
        const chatDate = new Date(parseInt(chat.id));
        time.textContent = chatDate.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

        const deleteBtn = document.createElement('button');
        deleteBtn.type = 'button';
        deleteBtn.className = 'chat-bubble-delete';
        deleteBtn.setAttribute('aria-label', 'Delete chat');
        deleteBtn.title = 'Delete chat';
        deleteBtn.textContent = '×';
        deleteBtn.addEventListener('click', (event) => {
            event.stopPropagation();
            deleteChat(chat.id);
        });
        
        bubble.appendChild(title);
        bubble.appendChild(preview);
        bubble.appendChild(time);
        bubble.appendChild(deleteBtn);
        
        bubble.addEventListener('click', () => {
            loadChat(chat.id);
        });
        
        return bubble;
    }

    // Load chat bubbles
    function loadChatBubbles() {
        if (!chatBubblesContainer) return;
        
        chatBubblesContainer.innerHTML = '';
        chatHistory.slice().reverse().forEach(chat => {
            const bubble = createChatBubble(chat);
            chatBubblesContainer.appendChild(bubble);
        });
        
        // Mark active chat
        if (currentChatId) {
            const activeBubble = chatBubblesContainer.querySelector(`[data-chat-id="${currentChatId}"]`);
            if (activeBubble) {
                activeBubble.classList.add('active');
            }
        }
    }

    // Load a specific chat - continues the conversation
    function loadChat(chatId) {
        const chat = chatHistory.find(c => c.id === chatId);
        if (!chat) return;

        // Set current chat ID so new messages continue in this chat
        currentChatId = chatId;
        
        // Clear current chat display
        if (chatContainer) {
            chatContainer.innerHTML = '';
        }
        
        // Load all messages from this chat to continue the conversation
        chat.messages.forEach(msg => {
            addMessageToChat(msg.role, msg.content);
        });

        if (chat.messages.length === 0 && chatContainer) {
            chatContainer.innerHTML = '<div class="welcome-message"><h1>How can I help you today?</h1></div>';
        }

        // Update active bubble visual state
        document.querySelectorAll('.chat-bubble').forEach(bubble => {
            bubble.classList.remove('active');
        });
        const activeBubble = chatBubblesContainer.querySelector(`[data-chat-id="${chatId}"]`);
        if (activeBubble) {
            activeBubble.classList.add('active');
        }

        // Scroll to bottom to show latest messages
        chatContainer.scrollTop = chatContainer.scrollHeight;
        
        // Focus input for continuing the chat
        if (messageInput) {
            messageInput.focus();
        }
    }

    // Auto-resize textarea
    if (messageInput) {
        messageInput.addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = this.scrollHeight + 'px';
        });
    }

    // Add message to chat
    function addMessageToChat(role, content) {
        if (!chatContainer) return;

        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${role}`;
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = role === 'user' ? 'U' : 'AI';
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.textContent = content;
        
        messageDiv.appendChild(avatar);
        messageDiv.appendChild(contentDiv);
        
        // Remove welcome message if exists
        const welcomeMsg = chatContainer.querySelector('.welcome-message');
        if (welcomeMsg) {
            welcomeMsg.remove();
        }

        chatContainer.appendChild(messageDiv);
        
        // Scroll to bottom smoothly after message is added
        setTimeout(() => {
            chatContainer.scrollTop = chatContainer.scrollHeight;
        }, 10);
    }

    // Send message
    if (chatForm) {
        chatForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const message = messageInput.value.trim();
            if (!message) return;

            // Disable input
            if (messageInput) messageInput.disabled = true;
            if (sendBtn) sendBtn.disabled = true;

            // Add user message
            addMessageToChat('user', message);
            
            // Clear input
            if (messageInput) {
                messageInput.value = '';
                messageInput.style.height = 'auto';
            }

            // Check if a chat is selected
            if (!currentChatId) {
                // Show message to select a chat or create new one
                alert('Please select a chat or create a new chat first!');
                if (messageInput) messageInput.disabled = false;
                if (sendBtn) sendBtn.disabled = false;
                return;
            }

            // Get current chat and add user message
            const currentChat = chatHistory.find(c => c.id === currentChatId);
            if (currentChat) {
                currentChat.messages.push({
                    role: 'user',
                    content: message
                });
            } else {
                // If chat doesn't exist, create it (shouldn't happen, but safety check)
                chatHistory.push({
                    id: currentChatId,
                    messages: [{
                        role: 'user',
                        content: message
                    }]
                });
            }

            // Save to localStorage
            saveChatsToStorage();

            await sendMessageToBackend(currentChatId, message);
        });
    }

    // Function to send message to backend (ready for FastAPI integration)
    async function sendMessageToBackend(chatId, userMessage) {
        const provider = providerSelect ? providerSelect.value : (defaultProvider || 'openai');
        const url = new URL(`${API_BASE_URL}/learn`);
        url.searchParams.append('user_id', userId);
        url.searchParams.append('query', userMessage);
        url.searchParams.append('provider', provider);

        try {
            const response = await fetch(url.toString(), {
                method: 'POST',
                headers: {
                    'Accept': 'application/json',
                }
            });

            const data = await response.json();

            if (!response.ok || data.status !== 'success') {
                const errorMessage = data.response || data.detail || 'Something went wrong. Please try again.';
                addMessageToChat('assistant', `⚠️ ${errorMessage}`);
                return;
            }

            const aiResponse = (data.response || '').trim() || 'No response from the tutor.';

            addMessageToChat('assistant', aiResponse);

            const currentChat = chatHistory.find(c => c.id === chatId);
            if (currentChat) {
                currentChat.messages.push({
                    role: 'assistant',
                    content: aiResponse,
                    provider: data.provider || provider,
                    timestamp: new Date().toISOString()
                });
            }

            saveChatsToStorage();
            loadChatBubbles();
        } catch (error) {
            console.error('Error sending message to backend:', error);
            addMessageToChat('assistant', '⚠️ Unable to reach the learning service. Please check that the server is running.');
        } finally {
            if (messageInput) messageInput.disabled = false;
            if (sendBtn) sendBtn.disabled = false;
            if (messageInput) messageInput.focus();
        }
    }

    // Function to create a new chat (creates new bubble and starts fresh conversation)
    function createNewChat() {
        // Create new chat ID
        currentChatId = Date.now().toString();
        
        // Create new chat object
        const newChat = {
            id: currentChatId,
            messages: []
        };
        
        // Add to chat history
        chatHistory.push(newChat);
        
        // Save to localStorage
        saveChatsToStorage();
        
        // Clear chat display and show welcome message
        if (chatContainer) {
            chatContainer.innerHTML = '<div class="welcome-message"><h1>How can I help you today?</h1></div>';
        }
        
        // Remove active state from all bubbles
        document.querySelectorAll('.chat-bubble').forEach(bubble => {
            bubble.classList.remove('active');
        });
        
        // Reload bubbles to show new one
        loadChatBubbles();
        
        // Mark new bubble as active
        const newBubble = chatBubblesContainer.querySelector(`[data-chat-id="${currentChatId}"]`);
        if (newBubble) {
            newBubble.classList.add('active');
        }
        
        // Focus input for new chat
        if (messageInput) messageInput.focus();
    }

    function deleteChat(chatId) {
        const index = chatHistory.findIndex(chat => chat.id === chatId);
        if (index === -1) return;

        chatHistory.splice(index, 1);
        saveChatsToStorage();

        if (currentChatId === chatId) {
            if (chatHistory.length) {
                currentChatId = chatHistory[chatHistory.length - 1].id;
                loadChat(currentChatId);
            } else {
                currentChatId = null;
                if (chatContainer) {
                    chatContainer.innerHTML = '<div class="welcome-message"><h1>How can I help you today?</h1></div>';
                }
            }
        }

        loadChatBubbles();
    }

    // New Chat button
    if (newChatBtn) {
        newChatBtn.addEventListener('click', () => {
            createNewChat();
        });
    }

    // Logout
    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => {
            if (confirm('Are you sure you want to logout?')) {
                localStorage.removeItem('currentUser');
                sessionStorage.removeItem('currentUser');
                window.location.href = 'index.html';
            }
        });
    }

    // Load chat bubbles
    loadChatBubbles();

    if (chatHistory.length === 0) {
        createNewChat();
    } else {
        currentChatId = chatHistory[chatHistory.length - 1].id;
        loadChat(currentChatId);
    }

    // Focus input on load
    if (messageInput) {
        setTimeout(() => messageInput.focus(), 100);
    }
});

