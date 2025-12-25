from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash  
import sqlite3

app = Flask(__name__)
app.secret_key = 'super_secret_key_change_in_production'  

DB_NAME = 'database.db'

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL  
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            task TEXT NOT NULL,
            completed INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
       
        hashed_password = generate_password_hash(password)
        
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)', 
                         (username, email, hashed_password))
            conn.commit()
            flash('Registration successful! You can now log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email already exists!', 'error')
        finally:
            conn.close()
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()
        

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['email'] = user['email']
            return redirect(url_for('home'))
        else:
            flash('Invalid email or password!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    if request.method == 'POST':
        new_username = request.form['username']
        new_password = request.form['new_password']
        confirm_password = request.form['confirm_password']
        
        if new_password and new_password != confirm_password:
            flash('Passwords do not match!', 'error')
            conn.close()
            return render_template('profile.html', user=user)
        

        if new_password:
            hashed_new_password = generate_password_hash(new_password) 
            conn.execute('UPDATE users SET username = ?, password = ? WHERE id = ?',
                         (new_username, hashed_new_password, session['user_id']))
        else:
            conn.execute('UPDATE users SET username = ? WHERE id = ?',
                         (new_username, session['user_id']))
        
        conn.commit()
        session['username'] = new_username
        flash('Profile updated successfully!', 'success')
    
    conn.close()
    return render_template('profile.html', user=user)

@app.route('/', methods=['GET', 'POST'])
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    if request.method == 'POST':
        if 'task' in request.form:
            task_text = request.form['task']
            conn.execute('INSERT INTO tasks (user_id, task) VALUES (?, ?)', 
                        (session['user_id'], task_text))
            conn.commit()
        elif 'complete' in request.form:
            task_id = request.form['complete']
            conn.execute('UPDATE tasks SET completed = 1 WHERE id = ? AND user_id = ?', 
                        (task_id, session['user_id']))
            conn.commit()
    
    tasks = conn.execute('SELECT * FROM tasks WHERE user_id = ? AND completed = 0 ORDER BY id DESC', 
                        (session['user_id'],)).fetchall()
    conn.close()
    
    return render_template('home.html', username=session['username'], tasks=tasks)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)