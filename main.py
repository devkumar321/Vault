from flask import Flask, render_template, request, redirect, url_for, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

# Flask Code (Part 1)
app = Flask(__name__)
app.config['SECRET_KEY'] = 'The secret key goes here'

# Home route
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    return render_template('login.html')

# Flask Code (Part 2)
if __name__ == '__main__':
    app.run(debug=True)
