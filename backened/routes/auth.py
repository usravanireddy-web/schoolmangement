from fastapi import APIRouter, HTTPException, status
from database import db
from models.user_models import LoginRequest, UserResponse
from utils.security import verify_password
import mysql.connector
import logging

router = APIRouter(tags=["authentication"])
logger = logging.getLogger(__name__)

@router.post("/login", response_model=UserResponse)
async def login(login_data: LoginRequest):
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT u.id, u.email, u.password, u.first_name, u.last_name, 
                   u.phone, u.address, u.role, u.is_active
            FROM users u 
            WHERE u.email = %s AND u.role = %s
        """, (login_data.email, login_data.role))
        
        user = cursor.fetchone()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        if not verify_password(login_data.password, user['password']):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        if not user['is_active']:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is inactive"
            )
        
        # Return user data directly without token
        user_response = UserResponse(
            id=user['id'],
            email=user['email'],
            first_name=user['first_name'],
            last_name=user['last_name'],
            phone=user['phone'],
            address=user['address'],
            role=user['role'],
            is_active=user['is_active']
        )
        
        return user_response
        
    except mysql.connector.Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {str(e)}"
        )
    finally:
        cursor.close()

@router.get("/test-auth")
async def test_auth():
    return {"message": "Auth routes are working!"}