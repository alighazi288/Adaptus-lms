// Wait for DOM to be ready
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded, initializing...');
    
    // DOM Elements
    const cardWrapper = document.getElementById('cardWrapper');
    const signinForm = document.getElementById('signinForm');
    const signupForm = document.getElementById('signupForm');
    const switchToSignup = document.getElementById('switchToSignup');
    const switchToSignin = document.getElementById('switchToSignin');
    const message = document.getElementById('message');
    
    console.log('Elements found:', {
        cardWrapper: !!cardWrapper,
        signinForm: !!signinForm,
        signupForm: !!signupForm,
        switchToSignup: !!switchToSignup,
        switchToSignin: !!switchToSignin,
        message: !!message
    });

    // Initialize - Load saved users from localStorage
    let users = JSON.parse(localStorage.getItem('users')) || [];

    // Switch between Sign In and Sign Up
    if (switchToSignup) {
        switchToSignup.addEventListener('click', (e) => {
            e.preventDefault();
            console.log('Switch to signup clicked');
            if (cardWrapper) {
                cardWrapper.classList.add('flipped');
                console.log('Card flipped');
            }
        });
    } else {
        console.error('switchToSignup element not found');
    }

    if (switchToSignin) {
        switchToSignin.addEventListener('click', (e) => {
            e.preventDefault();
            console.log('Switch to signin clicked');
            if (cardWrapper) {
                cardWrapper.classList.remove('flipped');
                console.log('Card unflipped');
            }
        });
    } else {
        console.error('switchToSignin element not found');
    }

    // Show message function
    function showMessage(text, type = 'success') {
        if (message) {
            message.textContent = text;
            message.className = `message ${type} show`;
            setTimeout(() => {
                message.classList.remove('show');
            }, 3000);
        }
    }

    // Form validation
    function validateEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    }

    function validatePassword(password) {
        return password.length >= 6;
    }

    // Sign In Handler
    if (signinForm) {
        signinForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            console.log('Sign in form submitted');
    
            const email = document.getElementById('signinEmail').value.trim();
            const password = document.getElementById('signinPassword').value;
            const rememberMe = document.getElementById('rememberMe').checked;
            const submitBtn = signinForm.querySelector('.btn-primary');
            
            // Validation
            if (!validateEmail(email)) {
                showMessage('Please enter a valid email address', 'error');
                return;
            }
            
            if (!validatePassword(password)) {
                showMessage('Password must be at least 6 characters', 'error');
                return;
            }
            
            // Show loading state
            if (submitBtn) {
                submitBtn.classList.add('loading');
                submitBtn.disabled = true;
            }
            
            // Simulate API call
            await new Promise(resolve => setTimeout(resolve, 1000));
            
            // Check if user exists
            const user = users.find(u => u.email === email && u.password === password);
            
            if (submitBtn) {
                submitBtn.classList.remove('loading');
                submitBtn.disabled = false;
            }
            
            if (user) {
                // Save session
                if (rememberMe) {
                    localStorage.setItem('currentUser', JSON.stringify({
                        email: user.email,
                        name: user.name,
                        rememberMe: true
                    }));
                } else {
                    sessionStorage.setItem('currentUser', JSON.stringify({
                        email: user.email,
                        name: user.name,
                        rememberMe: false
                    }));
                }
                
                showMessage(`Welcome back, ${user.name}!`, 'success');
                
                // Redirect to dashboard after successful login
                setTimeout(() => {
                    console.log('User logged in:', user);
                    window.location.href = 'dashboard.html';
                }, 1500);
            } else {
                showMessage('Invalid email or password', 'error');
            }
        });
    }

    // Sign Up Handler
    if (signupForm) {
        signupForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            console.log('Sign up form submitted');
            
            const name = document.getElementById('signupName').value.trim();
            const email = document.getElementById('signupEmail').value.trim();
            const password = document.getElementById('signupPassword').value;
            const confirmPassword = document.getElementById('signupConfirmPassword').value;
            const submitBtn = signupForm.querySelector('.btn-primary');
            
            // Validation
            if (name.length < 2) {
                showMessage('Name must be at least 2 characters', 'error');
                return;
            }
            
            if (!validateEmail(email)) {
                showMessage('Please enter a valid email address', 'error');
                return;
            }
            
            if (!validatePassword(password)) {
                showMessage('Password must be at least 6 characters', 'error');
                return;
            }
            
            if (password !== confirmPassword) {
                showMessage('Passwords do not match', 'error');
                return;
            }
            
            // Check if user already exists
            if (users.find(u => u.email === email)) {
                showMessage('An account with this email already exists', 'error');
                return;
            }
            
            // Show loading state
            if (submitBtn) {
                submitBtn.classList.add('loading');
                submitBtn.disabled = true;
            }
            
            // Simulate API call
            await new Promise(resolve => setTimeout(resolve, 1000));
            
            // Create new user
            const newUser = {
                id: Date.now(),
                name: name,
                email: email,
                password: password,
                createdAt: new Date().toISOString()
            };
            
            users.push(newUser);
            localStorage.setItem('users', JSON.stringify(users));
            
            if (submitBtn) {
                submitBtn.classList.remove('loading');
                submitBtn.disabled = false;
            }
            
            showMessage('Account created successfully! Please sign in.', 'success');
            
            // Switch to sign in form
            setTimeout(() => {
                if (cardWrapper) {
                    cardWrapper.classList.remove('flipped');
                }
                if (signupForm) {
                    signupForm.reset();
                }
                
                // Pre-fill email in sign in form
                const signinEmailInput = document.getElementById('signinEmail');
                if (signinEmailInput) {
                    signinEmailInput.value = email;
                }
            }, 1500);
        });
    }


    // Check if user is already logged in
    const currentUser = localStorage.getItem('currentUser') || sessionStorage.getItem('currentUser');
    if (currentUser) {
        try {
            const user = JSON.parse(currentUser);
            showMessage(`Welcome back, ${user.name}!`, 'success');
        } catch (e) {
            console.error('Error parsing user data:', e);
        }
    }

    // Add input animations
    const inputs = document.querySelectorAll('input[type="email"], input[type="password"], input[type="text"]');
    inputs.forEach(input => {
        input.addEventListener('focus', function() {
            if (this.parentElement) {
                this.parentElement.style.transform = 'translateZ(15px) scale(1.02)';
            }
        });
        
        input.addEventListener('blur', function() {
            if (this.parentElement) {
                this.parentElement.style.transform = '';
            }
        });
    });
});

