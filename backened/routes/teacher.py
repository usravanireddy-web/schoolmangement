from fastapi import APIRouter, HTTPException
from database import db
from models.academic_models import GradeBase
import mysql.connector

router = APIRouter(tags=["teachers"])

@router.post("/grades")
async def add_grade(grade_data: GradeBase):
    """Add grade for student"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            INSERT INTO grades (student_id, subject, grade, grade_type, max_marks, obtained_marks)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            grade_data.student_id, grade_data.subject, grade_data.grade,
            grade_data.grade_type, grade_data.max_marks, grade_data.obtained_marks
        ))
        
        connection.commit()
        return {"message": "Grade added successfully"}
        
    except mysql.connector.Error as e:
        connection.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()

@router.post("/attendance")
async def mark_attendance(attendance_data: dict):
    """Mark attendance for student"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            INSERT INTO attendance (student_id, date, status, subject)
            VALUES (%s, %s, %s, %s)
        """, (
            attendance_data['student_id'], attendance_data['date'],
            attendance_data['status'], attendance_data.get('subject')
        ))
        
        connection.commit()
        return {"message": "Attendance marked successfully"}
        
    except mysql.connector.Error as e:
        connection.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()