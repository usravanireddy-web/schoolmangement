from fastapi import APIRouter, HTTPException
from database import db
from models.user_models import UserCreate, UserResponse, StudentWithParentCreate
from models.system_models import AnnouncementBase, AnnouncementResponse
from utils.security import get_password_hash
from typing import List
import mysql.connector

router = APIRouter(tags=["admin"])

@router.post("/users", response_model=UserResponse)
async def create_user(user_data: UserCreate):
    """Create new user (for admin, teacher roles)"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE email = %s", (user_data.email,))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Hash password
        hashed_password = get_password_hash(user_data.password)
        
        # Insert user
        cursor.execute("""
            INSERT INTO users (email, password, first_name, last_name, phone, address, role, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            user_data.email, hashed_password, user_data.first_name, 
            user_data.last_name, user_data.phone, user_data.address, 
            user_data.role.value, True
        ))
        
        user_id = cursor.lastrowid
        
        # Create role-specific records
        if user_data.role == 'teacher':
            staff_id = f"TCH{user_id:04d}"
            cursor.execute("""
                INSERT INTO staff (user_id, staff_id, staff_role, department, hire_date)
                VALUES (%s, %s, %s, %s, %s)
            """, (user_id, staff_id, 'teacher', 'General', '2024-01-01'))
        
        elif user_data.role == 'parent':
            cursor.execute("""
                INSERT INTO parents (user_id, relationship)
                VALUES (%s, %s)
            """, (user_id, 'Parent'))
        
        connection.commit()
        
        return UserResponse(
            id=user_id,
            email=user_data.email,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            phone=user_data.phone,
            address=user_data.address,
            role=user_data.role.value,
            is_active=True
        )
        
    except mysql.connector.Error as e:
        connection.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        cursor.close()

@router.post("/students")
async def create_student_with_parent(student_data: StudentWithParentCreate):
    """Create student with parent automatically"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        connection.start_transaction()
        
        # Check if student email already exists
        cursor.execute("SELECT id FROM users WHERE email = %s", (student_data.email,))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Student email already registered")
        
        # Check if parent email already exists
        cursor.execute("SELECT id FROM users WHERE email = %s", (student_data.parent_email,))
        existing_parent_user = cursor.fetchone()
        
        parent_id = None
        
        if existing_parent_user:
            # Parent user exists, check if parent record exists
            parent_user_id = existing_parent_user['id']
            cursor.execute("SELECT id FROM parents WHERE user_id = %s", (parent_user_id,))
            existing_parent = cursor.fetchone()
            
            if existing_parent:
                parent_id = existing_parent['id']
            else:
                # Create parent record for existing user
                cursor.execute("""
                    INSERT INTO parents (user_id, occupation, relationship)
                    VALUES (%s, %s, %s)
                """, (parent_user_id, student_data.parent_occupation, student_data.relationship))
                parent_id = cursor.lastrowid
        else:
            # Create new parent user
            parent_hashed_password = get_password_hash(student_data.parent_password)
            
            cursor.execute("""
                INSERT INTO users (email, password, first_name, last_name, phone, address, role, is_active)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                student_data.parent_email, parent_hashed_password, 
                student_data.parent_first_name, student_data.parent_last_name,
                student_data.parent_phone, student_data.parent_address,
                "parent", True
            ))
            
            parent_user_id = cursor.lastrowid
            
            # Create parent record
            cursor.execute("""
                INSERT INTO parents (user_id, occupation, relationship)
                VALUES (%s, %s, %s)
            """, (parent_user_id, student_data.parent_occupation, student_data.relationship))
            
            parent_id = cursor.lastrowid
        
        # Create student user
        student_hashed_password = get_password_hash(student_data.password)
        
        cursor.execute("""
            INSERT INTO users (email, password, first_name, last_name, phone, address, role, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            student_data.email, student_hashed_password, student_data.first_name, 
            student_data.last_name, student_data.phone, student_data.address, 
            "student", True
        ))
        
        student_user_id = cursor.lastrowid
        
        # Generate student_code
        student_code = f"STU{student_user_id:04d}"
        
        # Create student record with parent_id
        cursor.execute("""
            INSERT INTO students (user_id, parent_id, student_code, grade_level, enrollment_date, date_of_birth, emergency_contact)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            student_user_id, parent_id, student_code, student_data.grade_level,
            "2024-01-01", student_data.date_of_birth, student_data.emergency_contact
        ))
        
        student_db_id = cursor.lastrowid
        connection.commit()
        
        return {
            "message": "Student and Parent created successfully",
            "student": {
                "user_id": student_user_id,
                "student_id": student_db_id,
                "student_code": student_code,
                "email": student_data.email,
                "name": f"{student_data.first_name} {student_data.last_name}",
                "grade_level": student_data.grade_level
            },
            "parent": {
                "user_id": parent_user_id if not existing_parent_user else existing_parent_user['id'],
                "parent_id": parent_id,
                "email": student_data.parent_email,
                "name": f"{student_data.parent_first_name} {student_data.parent_last_name}",
                "relationship": student_data.relationship
            }
        }
        
    except mysql.connector.Error as e:
        connection.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        cursor.close()

@router.get("/users", response_model=List[UserResponse])
async def get_all_users():
    """Get all users"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT id, email, first_name, last_name, phone, address, role, is_active 
            FROM users 
            ORDER BY created_at DESC
        """)
        users = cursor.fetchall()
        return users
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()

@router.post("/announcements", response_model=AnnouncementResponse)
async def create_announcement(announcement_data: AnnouncementBase):
    """Create announcement"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Use admin user as creator
        cursor.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1")
        admin_user = cursor.fetchone()
        creator_id = admin_user['id'] if admin_user else 1
        
        cursor.execute("""
            INSERT INTO announcements (title, content, target_audience, created_by)
            VALUES (%s, %s, %s, %s)
        """, (
            announcement_data.title, announcement_data.content,
            announcement_data.target_audience, creator_id
        ))
        
        announcement_id = cursor.lastrowid
        connection.commit()
        
        return AnnouncementResponse(
            id=announcement_id,
            title=announcement_data.title,
            content=announcement_data.content,
            target_audience=announcement_data.target_audience,
            created_by=creator_id,
            created_at=None,
            author_name="Admin"
        )
        
    except mysql.connector.Error as e:
        connection.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()

@router.get("/parents")
async def get_all_parents():
    """Get all parents with student information"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT 
                p.*, 
                u.first_name, 
                u.last_name, 
                u.email, 
                u.phone,
                s.id as student_id,
                s.grade_level as student_class,
                su.first_name as student_first_name,
                su.last_name as student_last_name,
                su.email as student_email
            FROM parents p 
            JOIN users u ON p.user_id = u.id
            LEFT JOIN students s ON p.id = s.parent_id
            LEFT JOIN users su ON s.user_id = su.id
            ORDER BY u.first_name, u.last_name
        """)
        parents = cursor.fetchall()
        
        # Format the response to group students under each parent
        formatted_parents = []
        parent_map = {}
        
        for row in parents:
            parent_id = row['id']
            
            if parent_id not in parent_map:
                # Create parent object
                parent_obj = {
                    "parent_id": row['id'],
                    "user_id": row['user_id'],
                    "occupation": row['occupation'],
                    "relationship": row['relationship'],
                    "first_name": row['first_name'],
                    "last_name": row['last_name'],
                    "email": row['email'],
                    "phone": row['phone'],
                    "students": []
                }
                parent_map[parent_id] = parent_obj
                formatted_parents.append(parent_obj)
            
            # Add student information if available
            if row['student_id']:
                student_info = {
                    "student_id": row['student_id'],
                    "student_name": f"{row['student_first_name']} {row['student_last_name']}",
                    "student_first_name": row['student_first_name'],
                    "student_last_name": row['student_last_name'],
                    "student_email": row['student_email'],
                    "class": row['student_class']
                }
                parent_map[parent_id]['students'].append(student_info)
        
        return formatted_parents
        
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()

@router.get("/students")
async def get_all_students():
    """Get all students"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT s.*, u.first_name, u.last_name, u.email, u.phone,
                   p.user_id as parent_user_id,
                   pu.first_name as parent_first_name, pu.last_name as parent_last_name,
                   pu.email as parent_email, pu.phone as parent_phone
            FROM students s 
            JOIN users u ON s.user_id = u.id
            LEFT JOIN parents p ON s.parent_id = p.id
            LEFT JOIN users pu ON p.user_id = pu.id
        """)
        students = cursor.fetchall()
        return students
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()

@router.get("/staff")
async def get_all_staff():
    """Get all staff"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT s.*, u.first_name, u.last_name, u.email, u.phone 
            FROM staff s 
            JOIN users u ON s.user_id = u.id
        """)
        staff = cursor.fetchall()
        return staff
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()