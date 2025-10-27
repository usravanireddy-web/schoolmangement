from fastapi import APIRouter, HTTPException
from database import db
from typing import List
import mysql.connector

router = APIRouter(tags=["students"])

@router.get("/{student_id}/grades")
async def get_student_grades(student_id: int):
    """Get student's grades"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT subject, grade, grade_type, max_marks, obtained_marks, created_at
            FROM grades 
            WHERE student_id = %s
            ORDER BY created_at DESC
        """, (student_id,))
        grades = cursor.fetchall()
        return grades
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()

@router.get("/{student_id}/attendance")
async def get_student_attendance(student_id: int):
    """Get student's attendance"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT date, status, subject
            FROM attendance 
            WHERE student_id = %s
            ORDER BY date DESC
        """, (student_id,))
        attendance = cursor.fetchall()
        return attendance
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()