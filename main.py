from collections import Counter
from datetime import datetime
import json
import random
from typing import List
from fastapi import FastAPI, HTTPException
import pandas as pd
from pydantic import BaseModel
import uvicorn
from fastapi.middleware.cors import CORSMiddleware

# Initialize FastAPI app
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load users data from JSON file
def load_users():
    with open('datastore/users_data.json', 'r') as f:
        return json.load(f)

# Define the request model for login
class LoginRequest(BaseModel):
    username: str
    password: str

# Define the response model
class UserResponse(BaseModel):
    userid: int
    firstname: str
    lastname: str
    email: str
    username: str

class LoginResponse(BaseModel):
    Status: bool
    user: UserResponse = None
    message: str = None

# Login endpoint
@app.post("/login", response_model=LoginResponse)
def login(request: LoginRequest):
    users = load_users()

    # Check if the username exists and the password matches
    for user in users:
        if user['username'] == request.username and user['password'] == request.password:
            return LoginResponse(
                Status=True,
                user=UserResponse(
                    userid=user['userid'],
                    firstname=user['firstname'],
                    lastname=user['lastname'],
                    email=user['email'],
                    username=user['username']
                ),
                message="Login successful"
            )

    # If no matching user is found, return failure status
    return LoginResponse(
        Status=False,
        message="Invalid username or password"
    )

# File name for storing game data
GAME_DATA_FILE = "game_data.json"

# Pydantic model for request validation
class GameData(BaseModel):
    user_id: int
    difficulty: str
    score: int
    errors: int
    status: str
    moves: int
    time:str

# Helper function to load JSON file
def load_data(file_name):
    try:
        with open(file_name, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return []

# Helper function to save JSON file
def save_data(file_name, data):
    with open(file_name, "w") as file:
        json.dump(data, file, indent=4)

@app.post("/store_game")
def store_game(game_data: GameData):
    # Generate game_id and current timestamp
    game_id = random.randint(1000, 9999)
    timestamp = datetime.now().isoformat()

    # Prepare new game data entry
    new_game_data = {
        "game_id": game_id,
        "user_id": game_data.user_id,
        "timestamp": timestamp,
        "difficulty": game_data.difficulty,
        "score": game_data.score,
        "errors": game_data.errors,
        "status": game_data.status,
        "moves": game_data.moves,
        "time": game_data.time
    }

    # Load existing game data and append the new entry
    game_data_list = load_data(GAME_DATA_FILE)
    game_data_list.append(new_game_data)

    # Save the updated data back to the file
    save_data(GAME_DATA_FILE, game_data_list)

    return {"message": "Game data stored successfully!", "game_data": new_game_data}

@app.get("/getGames/{user_id}")
def getGames(user_id:int):
    games= load_data(GAME_DATA_FILE)
    user_games = [game for game in games if game["user_id"] == user_id]
    return {"games":user_games}
@app.get("/win-percentage/{user_id}")
async def win_percentage(user_id: int):
    games = load_data(GAME_DATA_FILE)
    # Get total games played by the user
    user_games = [game for game in games if game["user_id"] == user_id]
    total_games_played = len(user_games)
    
    # Get total games won by the user
    user_won_games = [game for game in user_games if game["status"] == "Completed"]
    total_games_won = len(user_won_games)
    
    # Calculate win percentage
    win_percentage = (total_games_won / total_games_played) * 100 if total_games_played > 0 else 0
    
    return {
        "user_id": user_id,
        "total_games_played": total_games_played,
        "total_games_won": total_games_won,
        "win_percentage": round(win_percentage, 2)
    }
@app.get("/most-played-level/{user_id}")
async def most_played_level(user_id: int):
    games = load_data(GAME_DATA_FILE)
    # Filter games for the specified user
    user_games = [game for game in games if game["user_id"] == user_id]

    if not user_games:
        return {"user_id": user_id, "most_played_level": None, "message": "No games found for this user."}

    # Count occurrences of each difficulty level
    difficulty_counts = Counter(game["difficulty"] for game in user_games)
    
    # Find the most played difficulty
    most_played_level = max(difficulty_counts, key=difficulty_counts.get)
    count = difficulty_counts[most_played_level]

    return {
        "user_id": user_id,
        "most_played_level": most_played_level,
        "play_count": count
    }

# JSON file path
users_file = "datastore/users_data.json"

# Helper function to load and save data
def load_users():
    with open(users_file, "r") as file:
        return json.load(file)

def save_users(users):
    with open(users_file, "w") as file:
        json.dump(users, file, indent=4)

# Pydantic model for registration
class RegisterModel(BaseModel):
    firstname: str
    lastname: str
    email: str
    username: str
    password: str

# Registration API
@app.post("/register")
async def register_user(registerModel: RegisterModel):
    # check for empty fields
    if not all([registerModel.firstname, registerModel.lastname, registerModel.email, registerModel.username, registerModel.password]):
        return {"status":False, "message":"All fields are required"}
    # Load existing users
    users = load_users()

    # Check if username or email already exists
    for user in users:
        if user["username"] == registerModel.username:
            return {"status":False, "message":"Username already exists"}
        if user["email"] == registerModel.email:
            return {"status":False, "message":"Email already exists"}

    # Generate a unique random user ID
    new_user_id = random.randint(1000, 9999)
    while any(user["userid"] == new_user_id for user in users):
        new_user_id = random.randint(1000, 9999)

    # Create new user object
    new_user = {
        "userid": new_user_id,
        "firstname": registerModel.firstname,
        "lastname": registerModel.lastname,
        "email": registerModel.email,
        "username": registerModel.username,
        "password": registerModel.password
    }

    # Append the new user to the list and save
    users.append(new_user)
    save_users(users)

    return {"status": True, "message": "User registered successfully", "user_id": new_user_id}

if __name__ == "__main__": 
    uvicorn.run(app, host="0.0.0.0", port=80000)