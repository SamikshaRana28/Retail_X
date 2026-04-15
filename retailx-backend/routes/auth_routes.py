from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from werkzeug.security import generate_password_hash, check_password_hash
import re
from bson import ObjectId
from extensions import mongo  # <--- Using the shared extension now

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

# Password validation regex
PASSWORD_REGEX = re.compile(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*[\W_]).{8,}$')

@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.json
    name = data.get("name") 
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"message": "Email and password are required"}), 400

    if not PASSWORD_REGEX.match(password):
        return jsonify({
            "message": (
                "Password must be at least 8 characters long and contain "
                "uppercase, lowercase, and a special character"
            )
        }), 400

    # Using mongo.db instead of a local users_collection
    if mongo.db.users.find_one({"email": email}):
        return jsonify({"message": "User already exists"}), 409

    hashed_password = generate_password_hash(password)

    new_user = {
        "name": name,
        "email": email,
        "password": hashed_password,
        "preferences": [],
        "role": "shopper"
    }
    
    result = mongo.db.users.insert_one(new_user)
    access_token = create_access_token(identity=email)

    return jsonify({
        "message": "Registration successful", 
        "token": access_token,
        "user": {
            "id": str(result.inserted_id),
            "email": email,
            "preferences": [],
            "role": "shopper"
        }
    }), 201

@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.json
    email = data.get("email")
    password = data.get("password")

    # Using mongo.db to find the user
    user = mongo.db.users.find_one({"email": email})

    if not user or not check_password_hash(user["password"], password):
        return jsonify({"message": "Invalid credentials"}), 401

    access_token = create_access_token(identity=email)

    return jsonify({
        "message": "Login successful", 
        "token": access_token,
        "user": {
            "id": str(user["_id"]),
            "name": user.get("name", "User"),
            "email": user["email"],
            "preferences": user.get("preferences", []),
            "role": user.get("role", "shopper") 
        }
    }), 200