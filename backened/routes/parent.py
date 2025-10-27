from fastapi import APIRouter, HTTPException
from database import db
import mysql.connector

router = APIRouter(tags=["parents"])

@router.get("/{parent_id}/children")
async def get_children(parent_id: int):
    """Get parent's children"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT s.id as student_id, u.first_name, u.last_name, u.email,
                   s.grade_level, s.student_code, s.enrollment_date
            FROM students s
            JOIN users u ON s.user_id = u.id
            WHERE s.parent_id = %s
        """, (parent_id,))
        children = cursor.fetchall()
        return children
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()

@router.get("/{parent_id}/children/{student_id}/grades")
async def get_child_grades(parent_id: int, student_id: int):
    """Get child's grades"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Verify the student belongs to the parent
        cursor.execute("""
            SELECT s.id FROM students s
            WHERE s.id = %s AND s.parent_id = %s
        """, (student_id, parent_id))
        
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Student not found")
        
        cursor.execute("""
            SELECT g.*, c.course_name 
            FROM grades g 
            JOIN courses c ON g.course_id = c.id 
            WHERE g.student_id = %s
            ORDER BY g.created_at DESC
        """, (student_id,))
        grades = cursor.fetchall()
        return grades
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()