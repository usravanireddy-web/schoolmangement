from fastapi import APIRouter, HTTPException
from database import db
import mysql.connector

router = APIRouter(tags=["dashboard"])

@router.get("/admin")
async def get_admin_dashboard():
    """Admin dashboard data"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Total counts
        cursor.execute("SELECT COUNT(*) as total FROM users WHERE role = 'student'")
        total_students = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM users WHERE role = 'teacher'")
        total_staff = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM users WHERE role = 'parent'")
        total_parents = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(DISTINCT grade_level) as total FROM students")
        active_classes = cursor.fetchone()['total']
        
        # Recent activities
        cursor.execute("""
            SELECT 'student_enrolled' as type, u.first_name, u.last_name, u.created_at
            FROM users u 
            WHERE u.role = 'student' 
            ORDER BY u.created_at DESC 
            LIMIT 5
        """)
        recent_activities = cursor.fetchall()
        
        # Upcoming events
        cursor.execute("""
            SELECT title, event_date, event_time 
            FROM events 
            WHERE event_date >= CURDATE() 
            ORDER BY event_date 
            LIMIT 5
        """)
        upcoming_events = cursor.fetchall()
        
        return {
            "role": "admin",
            "stats": {
                "total_students": total_students,
                "total_staff": total_staff,
                "total_parents": total_parents,
                "active_classes": active_classes
            },
            "recent_activities": recent_activities,
            "upcoming_events": upcoming_events,
            "quick_actions": [
                {"action": "add_student", "label": "Add Student"},
                {"action": "add_staff", "label": "Add Staff"},
                {"action": "post_announcement", "label": "Post Announcement"},
                {"action": "schedule_event", "label": "Schedule Event"}
            ]
        }
        
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()

@router.get("/student/{user_id}")
async def get_student_dashboard(user_id: int):
    """Student dashboard data"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Student info
        cursor.execute("""
            SELECT s.student_code, s.grade_level, s.enrollment_date,
                   u.first_name, u.last_name, u.email
            FROM students s 
            JOIN users u ON s.user_id = u.id
            WHERE s.user_id = %s
        """, (user_id,))
        student_info = cursor.fetchone()
        
        if not student_info:
            raise HTTPException(status_code=404, detail="Student not found")
        
        # Recent grades
        recent_grades = []
        try:
            cursor.execute("""
                SELECT subject, grade, grade_type, obtained_marks, created_at
                FROM grades
                WHERE student_id = %s
                ORDER BY created_at DESC
                LIMIT 5
            """, (user_id,))
            recent_grades = cursor.fetchall()
        except mysql.connector.Error:
            recent_grades = []
        
        # Recent attendance
        recent_attendance = []
        try:
            cursor.execute("""
                SELECT date, status, subject
                FROM attendance
                WHERE student_id = %s
                ORDER BY date DESC
                LIMIT 5
            """, (user_id,))
            recent_attendance = cursor.fetchall()
        except mysql.connector.Error:
            recent_attendance = []
        
        return {
            "role": "student",
            "student_info": student_info,
            "recent_grades": recent_grades,
            "recent_attendance": recent_attendance,
            "stats": {
                "total_grades": len(recent_grades),
                "attendance_this_month": len([a for a in recent_attendance if a['status'] == 'present'])
            }
        }
        
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()

@router.get("/teacher/{user_id}")
async def get_teacher_dashboard(user_id: int):
    """Teacher dashboard data"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Teacher info
        cursor.execute("""
            SELECT s.staff_id, s.department,
                   u.first_name, u.last_name, u.email
            FROM staff s 
            JOIN users u ON s.user_id = u.id
            WHERE s.user_id = %s
        """, (user_id,))
        teacher_info = cursor.fetchone()
        
        if not teacher_info:
            raise HTTPException(status_code=404, detail="Teacher not found")
        
        # Students in teacher's class/grade
        students_count = 0
        try:
            cursor.execute("""
                SELECT COUNT(*) as total 
                FROM students 
                WHERE grade_level = %s
            """, (teacher_info.get('department', 'Grade 1'),))
            students_count = cursor.fetchone()['total']
        except mysql.connector.Error:
            students_count = 0
        
        return {
            "role": "teacher",
            "teacher_info": teacher_info,
            "stats": {
                "total_students": students_count
            },
            "quick_actions": [
                {"action": "mark_attendance", "label": "Mark Attendance"},
                {"action": "add_grades", "label": "Add Grades"},
                {"action": "view_students", "label": "View Students"}
            ]
        }
        
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()

@router.get("/parent/{user_id}")
async def get_parent_dashboard(user_id: int):
    """Parent dashboard data"""
    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Get parent's children
        cursor.execute("""
            SELECT s.id as student_id, u.first_name, u.last_name, 
                   s.grade_level, s.student_code
            FROM students s
            JOIN users u ON s.user_id = u.id
            WHERE s.parent_id = (SELECT id FROM parents WHERE user_id = %s)
        """, (user_id,))
        children = cursor.fetchall()
        
        # Children's recent activities
        children_activities = []
        for child in children:
            # Recent grades
            cursor.execute("""
                SELECT subject, grade, grade_type, created_at
                FROM grades
                WHERE student_id = %s
                ORDER BY created_at DESC
                LIMIT 2
            """, (child['student_id'],))
            grades = cursor.fetchall()
            
            # Recent attendance
            cursor.execute("""
                SELECT date, status
                FROM attendance
                WHERE student_id = %s
                ORDER BY date DESC
                LIMIT 3
            """, (child['student_id'],))
            attendance = cursor.fetchall()
            
            children_activities.append({
                "student_id": child['student_id'],
                "student_name": f"{child['first_name']} {child['last_name']}",
                "grade_level": child['grade_level'],
                "recent_grades": grades,
                "recent_attendance": attendance
            })
        
        return {
            "role": "parent",
            "children": children_activities,
            "stats": {
                "total_children": len(children)
            }
        }
        
    except mysql.connector.Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()