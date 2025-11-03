from flask import Flask, request
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_migrate import Migrate

app = Flask(__name__)
CORS(app, resources={
    r"/*": {  # Allow all routes
        "origins": [
            "http://192.168.1.105:1010",
            "http://localhost:1010",
            "http://127.0.0.1:1010",
            "http://10.150.16.41:1010", #analysts
            "http://10.45.61.96:1010", #msu lab30
            "http://192.168.100.49:1010",
            "*"  # Allow all origins for development
        ],
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization", "Access-Control-Allow-Origin"],
        "supports_credentials": True
    }
})

# Configuration
app.config['SECRET_KEY'] = 'your-secret-key'  # Change this in production
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///acomo.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = "acom/static/uploads/images/"



app.app_context()
db = SQLAlchemy(app)
migrate = Migrate(app, db, render_as_batch = True)


from acom.api import routes #load all API endpoints