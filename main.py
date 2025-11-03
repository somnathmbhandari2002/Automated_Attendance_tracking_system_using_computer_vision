# from fastapi import FastAPI, File, UploadFile, Form, HTTPException, BackgroundTasks
# from fastapi.responses import JSONResponse
# from pydantic import BaseModel
# import face_recognition
# import numpy as np
# import cv2
# import io
# from PIL import Image
# from datetime import datetime
# from scipy.spatial import distance as dist
# from ultralytics import YOLO
# import smtplib
# from email.mime.text import MIMEText
# from email.mime.multipart import MIMEMultipart
# import os
# from typing import List, Tuple

# app = FastAPI(title="Face Attendance System with YOLOv8 + Blink Detection")

# # ------------------------------------------
# # Configuration
# # ------------------------------------------
# EMAIL_HOST = "smtp.gmail.com"  # Change based on your email provider
# EMAIL_PORT = 587
# EMAIL_USERNAME = "snipetech.upl@gmail.com"  # Replace with your professional email
# EMAIL_PASSWORD = "ldqc wnak cdwl ozzh"  # Replace with your app password

# # ------------------------------------------
# # Globals
# # ------------------------------------------
# employees_db = []
# yolo_model = YOLO("yolov8n.pt")  # lightweight COCO model

# # Blink detection constants
# EYE_AR_THRESH = 0.25
# EYE_AR_CONSEC_FRAMES = 3
# BLINK_COUNT_REQUIRED = 2  # Require at least 2 blinks for liveness

# # Facial landmarks indices for left and right eyes
# LEFT_EYE_INDICES = [36, 37, 38, 39, 40, 41]
# RIGHT_EYE_INDICES = [42, 43, 44, 45, 46, 47]

# # ------------------------------------------
# # Email Service
# # ------------------------------------------
# def send_attendance_email(employee_name: str, employee_email: str, login_time: str):
#     """Send professional attendance confirmation email"""
#     try:
#         # Create message
#         msg = MIMEMultipart()
#         msg['From'] = EMAIL_USERNAME
#         msg['To'] = employee_email
#         msg['Subject'] = f"Attendance Confirmation - {employee_name}"
        
#         # Email body
#         body = f"""
#         <html>
#             <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
#                 <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
#                     <div style="text-align: center; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px 10px 0 0; color: white;">
#                         <h1 style="margin: 0;">Welcome {employee_name}!</h1>
#                     </div>
#                     <div style="padding: 20px;">
#                         <p>Dear <strong>{employee_name}</strong>,</p>
#                         <p>Your attendance has been successfully recorded.</p>
#                         <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0;">
#                             <p style="margin: 0;"><strong>Login Time:</strong> {login_time}</p>
#                         </div>
#                         <p>Thank you for your punctuality and dedication.</p>
#                         <p>Best regards,<br><strong>HR Department</strong></p>
#                     </div>
#                     <div style="text-align: center; padding: 20px; background: #f8f9fa; border-radius: 0 0 10px 10px; margin-top: 20px;">
#                         <p style="margin: 0; color: #666; font-size: 12px;">
#                             This is an automated attendance notification. Please do not reply to this email.
#                         </p>
#                     </div>
#                 </div>
#             </body>
#         </html>
#         """
        
#         msg.attach(MIMEText(body, 'html'))
        
#         # Send email
#         with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
#             server.starttls()
#             server.login(EMAIL_USERNAME, EMAIL_PASSWORD)
#             server.send_message(msg)
            
#         print(f"Attendance email sent to {employee_name} at {employee_email}")
        
#     except Exception as e:
#         print(f"Failed to send email: {str(e)}")
#         # Don't raise exception to avoid breaking the attendance process

# # ------------------------------------------
# # Eye Aspect Ratio (for blink detection)
# # ------------------------------------------
# def eye_aspect_ratio(eye):
#     """Calculate the eye aspect ratio"""
#     # Compute the euclidean distances between the two sets of
#     # vertical eye landmarks (x, y)-coordinates
#     A = dist.euclidean(eye[1], eye[5])
#     B = dist.euclidean(eye[2], eye[4])
    
#     # Compute the euclidean distance between the horizontal
#     # eye landmark (x, y)-coordinates
#     C = dist.euclidean(eye[0], eye[3])
    
#     # Compute the eye aspect ratio
#     ear = (A + B) / (2.0 * C)
#     return ear

# def get_eye_landmarks(face_landmarks, frame_shape):
#     """Extract eye landmarks from facial landmarks"""
#     left_eye_points = []
#     right_eye_points = []
    
#     for idx in LEFT_EYE_INDICES:
#         point = face_landmarks[idx]
#         left_eye_points.append((point[0] * frame_shape[1], point[1] * frame_shape[0]))
    
#     for idx in RIGHT_EYE_INDICES:
#         point = face_landmarks[idx]
#         right_eye_points.append((point[0] * frame_shape[1], point[1] * frame_shape[0]))
    
#     return left_eye_points, right_eye_points

# # ------------------------------------------
# # Admin adds employee
# # ------------------------------------------
# @app.post("/admin/add-employee/")
# async def add_employee(
#     name: str = Form(...),
#     email: str = Form(...),
#     gender: str = Form(...),
#     age: int = Form(...),
#     domain: str = Form(...),
#     salary: float = Form(...),
#     check_in_time: str = Form(...),
#     check_out_time: str = Form(...),
#     image: UploadFile = File(...),
# ):
#     try:
#         image_bytes = await image.read()
#         img = face_recognition.load_image_file(io.BytesIO(image_bytes))
#         encodings = face_recognition.face_encodings(img)

#         if not encodings:
#             raise HTTPException(status_code=400, detail="No face detected in uploaded image")

#         employees_db.append({
#             "name": name,
#             "email": email,
#             "gender": gender,
#             "age": age,
#             "domain": domain,
#             "salary": salary,
#             "check_in_time": check_in_time,
#             "check_out_time": check_out_time,
#             "encoding": encodings[0]
#         })
#         return {"message": f"Employee {name} added successfully!"}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# # ------------------------------------------
# # Verification: YOLOv8 + Blink + Face Match
# # ------------------------------------------
# @app.get("/start-verification/")
# def start_verification(background_tasks: BackgroundTasks):
#     if not employees_db:
#         raise HTTPException(status_code=400, detail="No employee data found. Please upload first.")

#     # Initialize blink detection variables
#     blink_counter = 0
#     left_ear = 0
#     right_ear = 0
#     frame_counter = 0
#     consecutive_frames = 0
#     blink_detected = False
    
#     logged_in_name = None
#     logged_in_email = None

#     cap = cv2.VideoCapture(0)
#     if not cap.isOpened():
#         raise HTTPException(status_code=500, detail="Unable to access webcam")

#     try:
#         while True:
#             ret, frame = cap.read()
#             if not ret:
#                 break

#             # -----------------------------
#             # Step 1: Phone detection using YOLOv8
#             # -----------------------------
#             results = yolo_model(frame, verbose=False)
#             detected_objects = results[0].boxes
#             phone_detected = any(yolo_model.names[int(box.cls)] == "cell phone" for box in detected_objects)

#             if phone_detected:
#                 cv2.putText(frame, "📱 Phone Detected — Verification stopped",
#                             (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 3)
#                 cv2.imshow("Face Verification", frame)
#                 cv2.waitKey(2000)
#                 break

#             # -----------------------------
#             # Step 2: Face detection and blink detection
#             # -----------------------------
#             small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
#             rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            
#             # Detect face landmarks for blink detection
#             face_landmarks_list = face_recognition.face_landmarks(rgb_small_frame)
            
#             if face_landmarks_list:
#                 face_landmarks = face_landmarks_list[0]
                
#                 # Get eye landmarks
#                 left_eye_points, right_eye_points = get_eye_landmarks(face_landmarks, small_frame.shape)
                
#                 # Calculate eye aspect ratio for both eyes
#                 left_ear = eye_aspect_ratio(left_eye_points)
#                 right_ear = eye_aspect_ratio(right_eye_points)
                
#                 # Average the eye aspect ratio together for both eyes
#                 ear = (left_ear + right_ear) / 2.0
                
#                 # Draw eye contours
#                 left_eye_np = np.array(left_eye_points, dtype=np.int32)
#                 right_eye_np = np.array(right_eye_points, dtype=np.int32)
                
#                 # Scale points back to original frame size
#                 scale_x = frame.shape[1] / small_frame.shape[1]
#                 scale_y = frame.shape[0] / small_frame.shape[0]
                
#                 left_eye_scaled = (left_eye_np * [scale_x, scale_y]).astype(np.int32)
#                 right_eye_scaled = (right_eye_np * [scale_x, scale_y]).astype(np.int32)
                
#                 cv2.polylines(frame, [left_eye_scaled], True, (0, 255, 255), 2)
#                 cv2.polylines(frame, [right_eye_scaled], True, (0, 255, 255), 2)
                
#                 # Check if the eye aspect ratio is below the blink threshold
#                 if ear < EYE_AR_THRESH:
#                     consecutive_frames += 1
#                 else:
#                     # If eyes were closed for sufficient number of frames, increment blink counter
#                     if consecutive_frames >= EYE_AR_CONSEC_FRAMES:
#                         blink_counter += 1
#                         blink_detected = True
#                     consecutive_frames = 0
                
#                 # Display EAR and blink count
#                 cv2.putText(frame, f"EAR: {ear:.2f}", (10, 30),
#                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
#                 cv2.putText(frame, f"Blinks: {blink_counter}/{BLINK_COUNT_REQUIRED}", (10, 60),
#                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                
#                 if blink_detected:
#                     cv2.putText(frame, "BLINK DETECTED!", (10, 90),
#                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
#                     blink_detected = False

#             # -----------------------------
#             # Step 3: Face recognition
#             # -----------------------------
#             face_locations = face_recognition.face_locations(rgb_small_frame)
#             face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

#             match_found = False
#             for face_encoding, face_location in zip(face_encodings, face_locations):
#                 for employee in employees_db:
#                     face_distance = face_recognition.face_distance([employee["encoding"]], face_encoding)[0]
#                     confidence = round((1 - face_distance) * 100, 2)

#                     # Check if face matches AND sufficient blinks detected
#                     if confidence >= 60 and blink_counter >= BLINK_COUNT_REQUIRED:
#                         logged_in_name = employee["name"]
#                         logged_in_email = employee["email"]
#                         label = f"{employee['name']} - {confidence}% (Logged in ✅)"
#                         color = (0, 255, 0)
#                         match_found = True
#                         break
#                     else:
#                         blink_status = f" - Need {BLINK_COUNT_REQUIRED - blink_counter} more blinks" if blink_counter < BLINK_COUNT_REQUIRED else ""
#                         label = f"{employee['name']} - {confidence}%{blink_status}"
#                         color = (0, 165, 255)  # Orange for waiting for blinks

#                 # Scale face location back to original frame size
#                 top, right, bottom, left = face_location
#                 top = int(top * 2); right = int(right * 2); bottom = int(bottom * 2); left = int(left * 2)
                
#                 cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
#                 cv2.putText(frame, label, (left, top - 10),
#                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

#             # Display instructions
#             cv2.putText(frame, "Blink naturally to verify liveness", (10, frame.shape[0] - 20),
#                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

#             cv2.imshow("Face Verification", frame)

#             if cv2.waitKey(1) & 0xFF == ord("q"):
#                 break

#             if match_found:
#                 break

#     finally:
#         cap.release()
#         cv2.destroyAllWindows()

#     # -----------------------------
#     # Response and Email
#     # -----------------------------
#     if logged_in_name and logged_in_email:
#         now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
#         # Send email in background
#         background_tasks.add_task(
#             send_attendance_email, 
#             logged_in_name, 
#             logged_in_email, 
#             now
#         )
        
#         return JSONResponse(content={
#             "status": "Face matched and liveness verified — Logged in ✅",
#             "employee_name": logged_in_name,
#             "employee_email": logged_in_email,
#             "timestamp": now,
#             "blinks_detected": blink_counter,
#             "email_sent": True
#         })
#     else:
#         return JSONResponse(content={
#             "status": "No Match ❌ or Insufficient Blinks 🚫", 
#             "blinks_detected": blink_counter
#         })

# # ------------------------------------------
# # Test email endpoint
# # ------------------------------------------
# @app.post("/test-email/")
# async def test_email(background_tasks: BackgroundTasks):
#     """Test endpoint to verify email functionality"""
#     test_name = "John Doe"
#     test_email = "test@company.com"  # Replace with actual test email
#     test_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
#     background_tasks.add_task(send_attendance_email, test_name, test_email, test_time)
    
#     return {"message": "Test email sent successfully!"}

# # ------------------------------------------
# # Get all employees
# # ------------------------------------------
# @app.get("/employees/")
# async def get_employees():
#     return JSONResponse(content=employees_db)

# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run(app, host="0.0.0.0", port=8000)

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import face_recognition
import numpy as np
import cv2
import io
from PIL import Image
from datetime import datetime, time, timedelta
from scipy.spatial import distance as dist
from ultralytics import YOLO
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
import os
from typing import List, Tuple, Dict, Any
import json
import pandas as pd
from io import BytesIO  # Add this import
import calendar  # Add this import
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Face Attendance System with YOLOv8 + Blink Detection")

# ------------------------------------------
# CORS Configuration
# ------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins - change this in production!
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# ------------------------------------------
# Configuration
# ------------------------------------------
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USERNAME = "snipetech.upl@gmail.com"
EMAIL_PASSWORD = "ldqc wnak cdwl ozzh"

# Salary calculation constants
WORKING_DAYS_PER_MONTH = 26
WORKING_HOURS_PER_DAY = 8
HALF_DAY_HOURS = 4

# ------------------------------------------
# Globals
# ------------------------------------------
employees_db = []
attendance_records = []
salary_records = []  # Store salary records
yolo_model = YOLO("yolov8n.pt")

# Blink detection constants
EYE_AR_THRESH = 0.25
EYE_AR_CONSEC_FRAMES = 3
BLINK_COUNT_REQUIRED = 2

# ------------------------------------------
# Models
# ------------------------------------------
class AttendanceRecord(BaseModel):
    employee_name: str
    employee_email: str
    login_time: str
    logout_time: str
    scheduled_check_in: str
    scheduled_check_out: str
    login_delay_minutes: int
    logout_early_minutes: int
    total_working_minutes: int
    status: str
    day_salary: float
    working_hours_type: str  # "full_day", "half_day", "short_day"

class SalaryRecord(BaseModel):
    employee_name: str
    employee_email: str
    month: str
    year: int
    basic_salary: float
    total_days_worked: int
    full_days: int
    half_days: int
    short_days: int
    leaves_taken: int
    total_earned: float
    deductions: float
    net_salary: float

# ------------------------------------------
# Salary Calculation Functions
# ------------------------------------------
def calculate_daily_salary(monthly_salary: float) -> float:
    """Calculate daily salary based on monthly salary"""
    return monthly_salary / WORKING_DAYS_PER_MONTH

def calculate_hourly_salary(monthly_salary: float) -> float:
    """Calculate hourly salary based on monthly salary"""
    daily_salary = calculate_daily_salary(monthly_salary)
    return daily_salary / WORKING_HOURS_PER_DAY

def calculate_day_salary(monthly_salary: float, working_minutes: int, 
                        login_delay_minutes: int, logout_early_minutes: int) -> Tuple[float, str]:
    """
    Calculate day salary based on working time and punctuality
    
    Returns:
        Tuple[day_salary, working_hours_type]
    """
    hourly_salary = calculate_hourly_salary(monthly_salary)
    daily_salary = calculate_daily_salary(monthly_salary)
    
    # Calculate effective working hours
    working_hours = working_minutes / 60
    
    # Determine working hours type
    if working_hours >= WORKING_HOURS_PER_DAY - 0.5:  # 7.5+ hours considered full day
        working_hours_type = "full_day"
        base_salary = daily_salary
    elif working_hours >= HALF_DAY_HOURS - 0.5:  # 3.5+ hours considered half day
        working_hours_type = "half_day"
        base_salary = daily_salary * 0.5
    else:  # Less than 3.5 hours
        working_hours_type = "short_day"
        base_salary = daily_salary * (working_hours / WORKING_HOURS_PER_DAY)
    
    # Apply deductions for late arrival and early departure
    total_deduction_minutes = login_delay_minutes + logout_early_minutes
    deduction_amount = 0
    
    if total_deduction_minutes > 15:  # Only deduct if total delay > 15 minutes
        # Deduct proportional amount (5% deduction for every 30 minutes of delay)
        deduction_percentage = min((total_deduction_minutes / 30) * 0.05, 0.1)  # Max 10% deduction
        deduction_amount = base_salary * deduction_percentage
    
    day_salary = max(base_salary - deduction_amount, 0)
    
    return day_salary, working_hours_type

def generate_monthly_salary_slip(employee_name: str, employee_email: str, 
                                month: int, year: int) -> Dict[str, Any]:
    """Generate monthly salary slip for an employee"""
    
    # Find employee details
    employee = None
    for emp in employees_db:
        if emp["name"] == employee_name and emp["email"] == employee_email:
            employee = emp
            break
    
    if not employee:
        return None
    
    monthly_salary = employee["salary"]
    
    # Filter attendance records for the month
    month_attendance = []
    for record in attendance_records:
        if (record["employee_name"] == employee_name and 
            record["employee_email"] == employee_email and
            "logout_time" in record):
            
            record_date = datetime.strptime(record["login_time"], "%Y-%m-%d %H:%M:%S")
            if record_date.month == month and record_date.year == year:
                month_attendance.append(record)
    
    # Calculate working days statistics
    total_days_worked = len(month_attendance)
    full_days = sum(1 for record in month_attendance 
                   if record.get("working_hours_type") == "full_day")
    half_days = sum(1 for record in month_attendance 
                   if record.get("working_hours_type") == "half_day")
    short_days = sum(1 for record in month_attendance 
                    if record.get("working_hours_type") == "short_day")
    
    # Calculate total earned salary
    total_earned = sum(record.get("day_salary", 0) for record in month_attendance)
    
    # Calculate leaves (assuming standard working days)
    total_days_in_month = calendar.monthrange(year, month)[1]
    # Simple leaves calculation (can be enhanced based on company policy)
    leaves_taken = max(0, WORKING_DAYS_PER_MONTH - total_days_worked)
    
    # Calculate deductions for leaves
    daily_salary = calculate_daily_salary(monthly_salary)
    deductions = leaves_taken * daily_salary
    
    net_salary = monthly_salary - deductions
    
    salary_record = {
        "employee_name": employee_name,
        "employee_email": employee_email,
        "month": calendar.month_name[month],
        "year": year,
        "basic_salary": monthly_salary,
        "total_days_worked": total_days_worked,
        "full_days": full_days,
        "half_days": half_days,
        "short_days": short_days,
        "leaves_taken": leaves_taken,
        "total_earned": total_earned,
        "deductions": deductions,
        "net_salary": net_salary
    }
    
    # Store salary record
    salary_records.append(salary_record)
    
    return salary_record

def create_salary_slip_pdf(salary_data: Dict[str, Any]) -> BytesIO:
    """Create a PDF salary slip (simplified version using HTML)"""
    html_content = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .header {{ text-align: center; background: #667eea; color: white; padding: 20px; }}
            .company-name {{ font-size: 24px; font-weight: bold; }}
            .salary-slip {{ font-size: 20px; margin-top: 10px; }}
            .employee-info {{ margin: 20px 0; }}
            .salary-details {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
            .salary-details th, .salary-details td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
            .salary-details th {{ background-color: #f8f9fa; }}
            .total {{ font-weight: bold; background-color: #f8f9fa; }}
            .footer {{ text-align: center; margin-top: 30px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="header">
            <div class="company-name">SnipeTech Solutions</div>
            <div class="salary-slip">Salary Slip</div>
        </div>
        
        <div class="employee-info">
            <p><strong>Employee Name:</strong> {salary_data['employee_name']}</p>
            <p><strong>Employee Email:</strong> {salary_data['employee_email']}</p>
            <p><strong>Period:</strong> {salary_data['month']} {salary_data['year']}</p>
        </div>
        
        <table class="salary-details">
            <tr>
                <th>Description</th>
                <th>Amount (₹)</th>
            </tr>
            <tr>
                <td>Basic Salary</td>
                <td>{salary_data['basic_salary']:,.2f}</td>
            </tr>
            <tr>
                <td>Total Days Worked</td>
                <td>{salary_data['total_days_worked']}</td>
            </tr>
            <tr>
                <td>Full Days: {salary_data['full_days']}</td>
                <td></td>
            </tr>
            <tr>
                <td>Half Days: {salary_data['half_days']}</td>
                <td></td>
            </tr>
            <tr>
                <td>Short Days: {salary_data['short_days']}</td>
                <td></td>
            </tr>
            <tr>
                <td>Leaves Taken</td>
                <td>{salary_data['leaves_taken']}</td>
            </tr>
            <tr>
                <td>Total Earned (Based on attendance)</td>
                <td>{salary_data['total_earned']:,.2f}</td>
            </tr>
            <tr>
                <td>Deductions (for leaves)</td>
                <td>-{salary_data['deductions']:,.2f}</td>
            </tr>
            <tr class="total">
                <td>Net Salary Payable</td>
                <td>₹{salary_data['net_salary']:,.2f}</td>
            </tr>
        </table>
        
        <div class="footer">
            <p>This is a computer-generated salary slip and does not require signature.</p>
            <p>HR Department - SnipeTech Solutions</p>
        </div>
    </body>
    </html>
    """
    # For simplicity, returning HTML content
    # In production, you can use libraries like WeasyPrint or ReportLab to generate actual PDF
    return BytesIO(html_content.encode())


# ------------------------------------------
# Enhanced Email Services with Salary Information
# ------------------------------------------
def send_login_email(employee_name: str, employee_email: str, login_time: str, 
                    check_in_time: str, is_late: bool = False, delay_minutes: int = 0):
    """Send professional login confirmation email"""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_USERNAME
        msg['To'] = employee_email
        msg['Subject'] = f"Login Confirmation - {employee_name}"
        
        if is_late:
            status_icon = "⚠️"
            status_text = "Delayed Arrival"
            status_color = "#ff6b35"
            status_message = f"<p>Please note that you arrived <strong>{delay_minutes} minutes</strong> after your scheduled check-in time. We encourage punctuality for better team coordination.</p>"
        else:
            status_icon = "✅"
            status_text = "On Time Arrival"
            status_color = "#28a745"
            status_message = "<p>Thank you for your punctuality and dedication to maintaining our team's schedule.</p>"
        
        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
                    <div style="text-align: center; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px 10px 0 0; color: white;">
                        <h1 style="margin: 0;">Welcome {employee_name}!</h1>
                    </div>
                    <div style="padding: 20px;">
                        <p>Dear <strong>{employee_name}</strong>,</p>
                        <p>Your login has been successfully recorded.</p>
                        
                        <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0;">
                            <h3 style="color: {status_color}; margin-top: 0;">{status_icon} {status_text}</h3>
                            <p style="margin: 5px 0;"><strong>Scheduled Check-in:</strong> {check_in_time}</p>
                            <p style="margin: 5px 0;"><strong>Actual Login Time:</strong> {login_time}</p>
                            {f'<p style="margin: 5px 0; color: {status_color};"><strong>Delay:</strong> {delay_minutes} minutes</p>' if is_late else ''}
                        </div>
                        
                        {status_message}
                        <p>Have a productive day!</p>
                        <p>Best regards,<br><strong>HR Department</strong></p>
                    </div>
                    <div style="text-align: center; padding: 20px; background: #f8f9fa; border-radius: 0 0 10px 10px; margin-top: 20px;">
                        <p style="margin: 0; color: #666; font-size: 12px;">
                            This is an automated attendance notification. Please do not reply to this email.
                        </p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        msg.attach(MIMEText(body, 'html'))
        
        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
            server.starttls()
            server.login(EMAIL_USERNAME, EMAIL_PASSWORD)
            server.send_message(msg)
            
        print(f"Login email sent to {employee_name} at {employee_email}")
        
    except Exception as e:
        print(f"Failed to send login email: {str(e)}")

def send_logout_email(employee_name: str, employee_email: str, login_time: str, logout_time: str, 
                     check_out_time: str, is_early: bool = False, early_minutes: int = 0, 
                     total_working_minutes: int = 0, day_salary: float = 0, working_hours_type: str = ""):
    """Send professional logout confirmation email with salary information"""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_USERNAME
        msg['To'] = employee_email
        msg['Subject'] = f"Logout Confirmation - {employee_name}"
        
        # Calculate working hours
        working_hours = total_working_minutes // 60
        working_minutes = total_working_minutes % 60
        
        # Determine email content based on punctuality
        if is_early:
            status_icon = "⚠️"
            status_text = "Early Departure"
            status_color = "#ff6b35"
            status_message = f"<p>Please note that you left <strong>{early_minutes} minutes</strong> before your scheduled check-out time. We encourage completing full working hours for optimal productivity.</p>"
        else:
            status_icon = "✅"
            status_text = "On Time Departure"
            status_color = "#28a745"
            status_message = "<p>Thank you for completing your full working hours. Great dedication!</p>"
        
        # Salary information
        salary_info = ""
        if day_salary > 0:
            salary_info = f"""
            <div style="background: #e8f5e8; padding: 15px; border-radius: 5px; margin: 15px 0; border-left: 4px solid #28a745;">
                <h4 style="color: #28a745; margin-top: 0;">💰 Daily Salary Summary</h4>
                <p style="margin: 5px 0;"><strong>Working Hours Type:</strong> {working_hours_type.replace('_', ' ').title()}</p>
                <p style="margin: 5px 0;"><strong>Day Salary Earned:</strong> ₹{day_salary:.2f}</p>
                <p style="margin: 5px 0; font-size: 12px; color: #666;">Note: Salary is calculated based on actual working hours and punctuality</p>
            </div>
            """
        
        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
                    <div style="text-align: center; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px 10px 0 0; color: white;">
                        <h1 style="margin: 0;">Goodbye {employee_name}!</h1>
                    </div>
                    <div style="padding: 20px;">
                        <p>Dear <strong>{employee_name}</strong>,</p>
                        <p>Your logout has been successfully recorded.</p>
                        
                        <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0;">
                            <h3 style="color: {status_color}; margin-top: 0;">{status_icon} {status_text}</h3>
                            <p style="margin: 5px 0;"><strong>Login Time:</strong> {login_time}</p>
                            <p style="margin: 5px 0;"><strong>Logout Time:</strong> {logout_time}</p>
                            <p style="margin: 5px 0;"><strong>Scheduled Check-out:</strong> {check_out_time}</p>
                            <p style="margin: 5px 0;"><strong>Total Working Time:</strong> {working_hours}h {working_minutes}m</p>
                            {f'<p style="margin: 5px 0; color: {status_color};"><strong>Early Departure:</strong> {early_minutes} minutes</p>' if is_early else ''}
                        </div>
                        
                        {salary_info}
                        {status_message}
                        <p>See you tomorrow!</p>
                        <p>Best regards,<br><strong>HR Department</strong></p>
                    </div>
                    <div style="text-align: center; padding: 20px; background: #f8f9fa; border-radius: 0 0 10px 10px; margin-top: 20px;">
                        <p style="margin: 0; color: #666; font-size: 12px;">
                            This is an automated attendance notification. Please do not reply to this email.
                        </p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        msg.attach(MIMEText(body, 'html'))
        
        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
            server.starttls()
            server.login(EMAIL_USERNAME, EMAIL_PASSWORD)
            server.send_message(msg)
            
        print(f"Logout email sent to {employee_name} at {employee_email}")
        print(f"Day salary: ₹{day_salary:.2f}, Working type: {working_hours_type}")
        
    except Exception as e:
        print(f"Failed to send logout email: {str(e)}")

def send_salary_slip_email(employee_name: str, employee_email: str, salary_data: Dict[str, Any]):
    """Send monthly salary slip email"""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_USERNAME
        msg['To'] = employee_email
        msg['Subject'] = f"Salary Slip - {salary_data['month']} {salary_data['year']} - {employee_name}"
        
        # Create salary slip PDF
        pdf_buffer = create_salary_slip_pdf(salary_data)
        
        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
                    <div style="text-align: center; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px 10px 0 0; color: white;">
                        <h1 style="margin: 0;">Salary Slip</h1>
                    </div>
                    <div style="padding: 20px;">
                        <p>Dear <strong>{employee_name}</strong>,</p>
                        <p>Please find your salary slip for <strong>{salary_data['month']} {salary_data['year']}</strong> attached.</p>
                        
                        <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0;">
                            <h3 style="color: #28a745; margin-top: 0;">💰 Salary Summary</h3>
                            <p style="margin: 5px 0;"><strong>Basic Salary:</strong> ₹{salary_data['basic_salary']:,.2f}</p>
                            <p style="margin: 5px 0;"><strong>Days Worked:</strong> {salary_data['total_days_worked']}</p>
                            <p style="margin: 5px 0;"><strong>Leaves Taken:</strong> {salary_data['leaves_taken']}</p>
                            <p style="margin: 5px 0;"><strong>Deductions:</strong> ₹{salary_data['deductions']:,.2f}</p>
                            <p style="margin: 5px 0; font-size: 18px; font-weight: bold; color: #28a745;">
                                <strong>Net Salary Payable:</strong> ₹{salary_data['net_salary']:,.2f}
                            </p>
                        </div>
                        
                        <p>If you have any questions regarding your salary, please contact the HR department.</p>
                        <p>Best regards,<br><strong>HR Department</strong></p>
                    </div>
                    <div style="text-align: center; padding: 20px; background: #f8f9fa; border-radius: 0 0 10px 10px; margin-top: 20px;">
                        <p style="margin: 0; color: #666; font-size: 12px;">
                            This is an automated salary slip notification. Please do not reply to this email.
                        </p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        msg.attach(MIMEText(body, 'html'))
        
        # Attach PDF (for now attaching HTML content, in production convert to actual PDF)
        attachment = MIMEApplication(pdf_buffer.getvalue(), _subtype="html")
        attachment.add_header('Content-Disposition', 'attachment', 
                            filename=f"Salary_Slip_{employee_name}_{salary_data['month']}_{salary_data['year']}.html")
        msg.attach(attachment)
        
        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
            server.starttls()
            server.login(EMAIL_USERNAME, EMAIL_PASSWORD)
            server.send_message(msg)
            
        print(f"Salary slip sent to {employee_name} at {employee_email}")
        
    except Exception as e:
        print(f"Failed to send salary slip email: {str(e)}")

# ------------------------------------------
# Eye Aspect Ratio (for blink detection)
# ------------------------------------------
def eye_aspect_ratio(eye):
    """Calculate the eye aspect ratio"""
    A = dist.euclidean(eye[1], eye[5])
    B = dist.euclidean(eye[2], eye[4])
    C = dist.euclidean(eye[0], eye[3])
    ear = (A + B) / (2.0 * C)
    return ear

def get_eye_points(face_landmarks):
    """Extract eye points from facial landmarks using string keys"""
    left_eye = face_landmarks.get('left_eye', [])
    right_eye = face_landmarks.get('right_eye', [])
    return left_eye, right_eye

# ------------------------------------------
# Existing utility functions (keep them as is)
# ------------------------------------------
def calculate_delay_minutes(current_time_str: str, scheduled_time_str: str) -> tuple:
    """Calculate if employee is late/early and by how many minutes"""
    try:
        current_time = datetime.strptime(current_time_str, "%Y-%m-%d %H:%M:%S")
        
        if ':' in scheduled_time_str:
            time_parts = scheduled_time_str.split(':')
            if len(time_parts) == 2:
                scheduled_time_str = f"{scheduled_time_str}:00"
            elif len(time_parts) == 3:
                pass
            else:
                print(f"Unexpected time format: {scheduled_time_str}")
                return False, 0, False, 0
        
        today_date = current_time.strftime("%Y-%m-%d")
        scheduled_time_str_full = f"{today_date} {scheduled_time_str}"
        
        try:
            scheduled_time = datetime.strptime(scheduled_time_str_full, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            scheduled_time = datetime.strptime(scheduled_time_str_full, "%Y-%m-%d %H:%M")
        
        time_diff_seconds = (current_time - scheduled_time).total_seconds()
        
        delay_minutes = max(0, int(time_diff_seconds // 60))
        early_minutes = max(0, int(-time_diff_seconds // 60))
        
        is_late = delay_minutes > 5
        is_early = early_minutes > 5
        
        return is_late, delay_minutes, is_early, early_minutes
        
    except Exception as e:
        print(f"Error calculating time difference: {str(e)}")
        return False, 0, False, 0

def calculate_working_minutes(login_time_str: str, logout_time_str: str) -> int:
    """Calculate total working minutes between login and logout"""
    try:
        login_time = datetime.strptime(login_time_str, "%Y-%m-%d %H:%M:%S")
        logout_time = datetime.strptime(logout_time_str, "%Y-%m-%d %H:%M:%S")
        
        working_seconds = (logout_time - login_time).total_seconds()
        working_minutes = int(working_seconds // 60)
        
        return working_minutes
    except Exception as e:
        print(f"Error calculating working minutes: {str(e)}")
        return 0

def eye_aspect_ratio(eye):
    """Calculate the eye aspect ratio"""
    A = dist.euclidean(eye[1], eye[5])
    B = dist.euclidean(eye[2], eye[4])
    C = dist.euclidean(eye[0], eye[3])
    ear = (A + B) / (2.0 * C)
    return ear

def get_eye_points(face_landmarks):
    """Extract eye points from facial landmarks using string keys"""
    left_eye = face_landmarks.get('left_eye', [])
    right_eye = face_landmarks.get('right_eye', [])
    return left_eye, right_eye

# ------------------------------------------
# Admin adds employee (with time format validation)
# ------------------------------------------
@app.post("/admin/add-employee/")
async def add_employee(
    name: str = Form(...),
    email: str = Form(...),
    gender: str = Form(...),
    age: int = Form(...),
    domain: str = Form(...),
    salary: float = Form(...),
    check_in_time: str = Form(...),
    check_out_time: str = Form(...),
    image: UploadFile = File(...),
):
    try:
        # Validate and normalize time format
        def normalize_time(time_str):
            if ':' in time_str:
                parts = time_str.split(':')
                if len(parts) == 2:
                    return f"{time_str}:00"  # Add seconds if missing
                elif len(parts) == 3:
                    return time_str  # Already has seconds
            return f"{time_str}:00:00"  # Default fallback
        
        normalized_check_in = normalize_time(check_in_time)
        normalized_check_out = normalize_time(check_out_time)
        
        image_bytes = await image.read()
        img = face_recognition.load_image_file(io.BytesIO(image_bytes))
        encodings = face_recognition.face_encodings(img)

        if not encodings:
            raise HTTPException(status_code=400, detail="No face detected in uploaded image")

        employees_db.append({
            "name": name,
            "email": email,
            "gender": gender,
            "age": age,
            "domain": domain,
            "salary": salary,
            "check_in_time": normalized_check_in,  # Store normalized time
            "check_out_time": normalized_check_out,  # Store normalized time
            "encoding": encodings[0].tolist()
        })
        
        print(f"Employee {name} added with check-in time: {normalized_check_in}, check-out time: {normalized_check_out}")
        return {"message": f"Employee {name} added successfully!"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ------------------------------------------
# Login Verification: YOLOv8 + Blink + Face Match
# ------------------------------------------
@app.get("/start-verification/")
def start_verification(background_tasks: BackgroundTasks):
    if not employees_db:
        raise HTTPException(status_code=400, detail="No employee data found. Please upload first.")

    # Initialize blink detection variables
    blink_counter = 0
    consecutive_frames = 0
    blink_detected = False
    
    logged_in_name = None
    logged_in_email = None
    logged_in_check_in_time = None
    logged_in_check_out_time = None

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise HTTPException(status_code=500, detail="Unable to access webcam")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Phone detection
            results = yolo_model(frame, verbose=False)
            detected_objects = results[0].boxes
            phone_detected = any(yolo_model.names[int(box.cls)] == "cell phone" for box in detected_objects)

            if phone_detected:
                cv2.putText(frame, "📱 Phone Detected — Verification stopped",
                            (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 3)
                cv2.imshow("Face Verification", frame)
                cv2.waitKey(2000)
                break

            # Face detection and blink detection
            small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
            rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            
            face_landmarks_list = face_recognition.face_landmarks(rgb_small_frame)
            
            if face_landmarks_list:
                face_landmarks = face_landmarks_list[0]
                left_eye_points, right_eye_points = get_eye_points(face_landmarks)
                
                if len(left_eye_points) >= 6 and len(right_eye_points) >= 6:
                    left_ear = eye_aspect_ratio(left_eye_points)
                    right_ear = eye_aspect_ratio(right_eye_points)
                    ear = (left_ear + right_ear) / 2.0
                    
                    # Blink detection logic
                    if ear < EYE_AR_THRESH:
                        consecutive_frames += 1
                    else:
                        if consecutive_frames >= EYE_AR_CONSEC_FRAMES:
                            blink_counter += 1
                            blink_detected = True
                        consecutive_frames = 0
                    
                    # Display info
                    cv2.putText(frame, f"EAR: {ear:.2f}", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                    cv2.putText(frame, f"Blinks: {blink_counter}/{BLINK_COUNT_REQUIRED}", (10, 60),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                    
                    if blink_detected:
                        cv2.putText(frame, "BLINK DETECTED!", (10, 90),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                        blink_detected = False

            # Face recognition
            face_locations = face_recognition.face_locations(rgb_small_frame)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

            match_found = False
            for face_encoding, face_location in zip(face_encodings, face_locations):
                for employee in employees_db:
                    employee_encoding = np.array(employee["encoding"])
                    face_distance = face_recognition.face_distance([employee_encoding], face_encoding)[0]
                    confidence = round((1 - face_distance) * 100, 2)

                    if confidence >= 60 and blink_counter >= BLINK_COUNT_REQUIRED:
                        logged_in_name = employee["name"]
                        logged_in_email = employee["email"]
                        logged_in_check_in_time = employee["check_in_time"]
                        logged_in_check_out_time = employee["check_out_time"]
                        label = f"{employee['name']} - {confidence}% (Logged in ✅)"
                        color = (0, 255, 0)
                        match_found = True
                        break
                    else:
                        blink_status = f" - Need {BLINK_COUNT_REQUIRED - blink_counter} more blinks" if blink_counter < BLINK_COUNT_REQUIRED else ""
                        label = f"{employee['name']} - {confidence}%{blink_status}"
                        color = (0, 165, 255)

                top, right, bottom, left = face_location
                top = int(top * 2); right = int(right * 2); bottom = int(bottom * 2); left = int(left * 2)
                
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                cv2.putText(frame, label, (left, top - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

            cv2.putText(frame, "Blink naturally to verify liveness", (10, frame.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            cv2.imshow("Face Verification", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

            if match_found:
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()

    # Response and Email
    if logged_in_name and logged_in_email and logged_in_check_in_time:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Calculate if employee is late
        is_late, delay_minutes, _, _ = calculate_delay_minutes(now, logged_in_check_in_time)
        
        # Store login record
        login_record = {
            "employee_name": logged_in_name,
            "employee_email": logged_in_email,
            "login_time": now,
            "scheduled_check_in": logged_in_check_in_time,
            "scheduled_check_out": logged_in_check_out_time,
            "login_delay_minutes": delay_minutes,
            "is_late": is_late,
            "status": "Logged In"
        }
        attendance_records.append(login_record)
        
        # Send email in background
        background_tasks.add_task(
            send_login_email, 
            logged_in_name, 
            logged_in_email, 
            now,
            logged_in_check_in_time,
            is_late,
            delay_minutes
        )
        
        return JSONResponse(content={
            "status": "Face matched and liveness verified — Logged in ✅",
            "employee_name": logged_in_name,
            "employee_email": logged_in_email,
            "timestamp": now,
            "scheduled_check_in": logged_in_check_in_time,
            "scheduled_check_out": logged_in_check_out_time,
            "is_late": is_late,
            "delay_minutes": delay_minutes,
            "blinks_detected": blink_counter,
            "email_sent": True
        })
    else:
        return JSONResponse(content={
            "status": "No Match ❌ or Insufficient Blinks 🚫", 
            "blinks_detected": blink_counter
        })

# ------------------------------------------
# Enhanced Logout Verification with Salary Calculation
# ------------------------------------------
@app.get("/logout-verification/")
def logout_verification(background_tasks: BackgroundTasks):
    if not employees_db:
        raise HTTPException(status_code=400, detail="No employee data found. Please upload first.")

    # Initialize blink detection variables
    blink_counter = 0
    consecutive_frames = 0
    blink_detected = False
    
    logged_out_name = None
    logged_out_email = None
    logged_out_check_out_time = None
    login_time = None
    monthly_salary = None

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise HTTPException(status_code=500, detail="Unable to access webcam")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Phone detection
            results = yolo_model(frame, verbose=False)
            detected_objects = results[0].boxes
            phone_detected = any(yolo_model.names[int(box.cls)] == "cell phone" for box in detected_objects)

            if phone_detected:
                cv2.putText(frame, "📱 Phone Detected — Verification stopped",
                            (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 3)
                cv2.imshow("Face Verification - Logout", frame)
                cv2.waitKey(2000)
                break

            # Face detection and blink detection
            small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
            rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            
            face_landmarks_list = face_recognition.face_landmarks(rgb_small_frame)
            
            if face_landmarks_list:
                face_landmarks = face_landmarks_list[0]
                left_eye_points, right_eye_points = get_eye_points(face_landmarks)
                
                if len(left_eye_points) >= 6 and len(right_eye_points) >= 6:
                    left_ear = eye_aspect_ratio(left_eye_points)
                    right_ear = eye_aspect_ratio(right_eye_points)
                    ear = (left_ear + right_ear) / 2.0
                    
                    # Blink detection logic
                    if ear < EYE_AR_THRESH:
                        consecutive_frames += 1
                    else:
                        if consecutive_frames >= EYE_AR_CONSEC_FRAMES:
                            blink_counter += 1
                            blink_detected = True
                        consecutive_frames = 0
                    
                    # Display info
                    cv2.putText(frame, f"EAR: {ear:.2f}", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                    cv2.putText(frame, f"Blinks: {blink_counter}/{BLINK_COUNT_REQUIRED}", (10, 60),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                    
                    if blink_detected:
                        cv2.putText(frame, "BLINK DETECTED!", (10, 90),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                        blink_detected = False

            # Face recognition
            face_locations = face_recognition.face_locations(rgb_small_frame)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

            match_found = False
            for face_encoding, face_location in zip(face_encodings, face_locations):
                for employee in employees_db:
                    employee_encoding = np.array(employee["encoding"])
                    face_distance = face_recognition.face_distance([employee_encoding], face_encoding)[0]
                    confidence = round((1 - face_distance) * 100, 2)

                    if confidence >= 60 and blink_counter >= BLINK_COUNT_REQUIRED:
                        logged_out_name = employee["name"]
                        logged_out_email = employee["email"]
                        logged_out_check_out_time = employee["check_out_time"]
                        monthly_salary = employee["salary"]
                        
                        # Find login time from attendance records
                        for record in reversed(attendance_records):
                            if record["employee_name"] == logged_out_name and record.get("status") == "Logged In":
                                login_time = record["login_time"]
                                break
                        
                        label = f"{employee['name']} - {confidence}% (Logged out ✅)"
                        color = (0, 255, 0)
                        match_found = True
                        break
                    else:
                        blink_status = f" - Need {BLINK_COUNT_REQUIRED - blink_counter} more blinks" if blink_counter < BLINK_COUNT_REQUIRED else ""
                        label = f"{employee['name']} - {confidence}%{blink_status}"
                        color = (0, 165, 255)

                top, right, bottom, left = face_location
                top = int(top * 2); right = int(right * 2); bottom = int(bottom * 2); left = int(left * 2)
                
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                cv2.putText(frame, label, (left, top - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

            cv2.putText(frame, "Blink naturally to verify logout", (10, frame.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            cv2.imshow("Face Verification - Logout", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

            if match_found:
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()

    # Response and Email with Salary Calculation
    if logged_out_name and logged_out_email and logged_out_check_out_time and login_time and monthly_salary:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Calculate if employee left early
        _, _, is_early, early_minutes = calculate_delay_minutes(now, logged_out_check_out_time)
        
        # Calculate total working minutes
        total_working_minutes = calculate_working_minutes(login_time, now)
        
        # Find login delay minutes from attendance record
        login_delay_minutes = 0
        for record in reversed(attendance_records):
            if record["employee_name"] == logged_out_name and record.get("status") == "Logged In":
                login_delay_minutes = record.get("login_delay_minutes", 0)
                break
        
        # Calculate day salary
        day_salary, working_hours_type = calculate_day_salary(
            monthly_salary, total_working_minutes, login_delay_minutes, early_minutes
        )
        
        # Update attendance record with salary information
        for record in reversed(attendance_records):
            if record["employee_name"] == logged_out_name and record.get("status") == "Logged In":
                record.update({
                    "logout_time": now,
                    "logout_early_minutes": early_minutes,
                    "total_working_minutes": total_working_minutes,
                    "status": "Early Departure" if is_early else "On Time Departure",
                    "day_salary": day_salary,
                    "working_hours_type": working_hours_type
                })
                break
        
        # Send email in background with salary information
        background_tasks.add_task(
            send_logout_email, 
            logged_out_name, 
            logged_out_email, 
            login_time,
            now,
            logged_out_check_out_time,
            is_early,
            early_minutes,
            total_working_minutes,
            day_salary,
            working_hours_type
        )
        
        return JSONResponse(content={
            "status": "Face matched and liveness verified — Logged out ✅",
            "employee_name": logged_out_name,
            "employee_email": logged_out_email,
            "login_time": login_time,
            "logout_time": now,
            "scheduled_check_out": logged_out_check_out_time,
            "is_early": is_early,
            "early_minutes": early_minutes,
            "total_working_minutes": total_working_minutes,
            "working_hours": f"{total_working_minutes // 60}h {total_working_minutes % 60}m",
            "day_salary": f"₹{day_salary:.2f}",
            "working_hours_type": working_hours_type,
            "blinks_detected": blink_counter,
            "email_sent": True
        })
    else:
        return JSONResponse(content={
            "status": "No Match ❌ or Insufficient Blinks 🚫", 
            "blinks_detected": blink_counter
        })
    
# ------------------------------------------
# New Endpoints for Salary Management
# ------------------------------------------
@app.get("/generate-salary-slip/")
async def generate_salary_slip(
    employee_name: str,
    employee_email: str,
    month: int,
    year: int,
    background_tasks: BackgroundTasks
):
    """Generate and send monthly salary slip"""
    try:
        salary_data = generate_monthly_salary_slip(employee_name, employee_email, month, year)
        
        if not salary_data:
            raise HTTPException(status_code=404, detail="Employee not found or no attendance records for the specified month")
        
        # Send salary slip email
        background_tasks.add_task(
            send_salary_slip_email,
            employee_name,
            employee_email,
            salary_data
        )
        
        return {
            "message": "Salary slip generated and sent successfully",
            "salary_data": salary_data
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating salary slip: {str(e)}")

@app.get("/salary-records/")
async def get_salary_records():
    """Get all salary records"""
    return JSONResponse(content=salary_records)

@app.get("/employee-salary-summary/{employee_name}")
async def get_employee_salary_summary(employee_name: str):
    """Get salary summary for a specific employee"""
    employee_records = [record for record in salary_records if record["employee_name"] == employee_name]
    
    if not employee_records:
        raise HTTPException(status_code=404, detail="No salary records found for this employee")
    
    # Calculate overall statistics
    total_earned = sum(record["net_salary"] for record in employee_records)
    avg_monthly_salary = total_earned / len(employee_records)
    
    return {
        "employee_name": employee_name,
        "total_records": len(employee_records),
        "total_earned": total_earned,
        "average_monthly_salary": avg_monthly_salary,
        "salary_history": employee_records
    }

# ------------------------------------------
# Test scenarios
# ------------------------------------------
@app.get("/test-late-scenario/")
async def test_late_scenario(background_tasks: BackgroundTasks):
    """Test endpoint to simulate late arrival"""
    test_name = "Somnath"
    test_email = "somnathjogi20@gmail.com"
    
    # Simulate logging in at 10:30 AM with scheduled time at 9:00 AM
    test_time = datetime.now().replace(hour=10, minute=30, second=0).strftime("%Y-%m-%d %H:%M:%S")
    scheduled_time = "09:00:00"
    
    is_late, delay_minutes, _, _ = calculate_delay_minutes(test_time, scheduled_time)
    
    background_tasks.add_task(
        send_login_email, 
        test_name, 
        test_email, 
        test_time,
        scheduled_time,
        is_late,
        delay_minutes
    )
    
    return {
        "message": "Late scenario test completed!",
        "scheduled_time": scheduled_time,
        "login_time": test_time,
        "is_late": is_late,
        "delay_minutes": delay_minutes
    }

@app.get("/test-early-scenario/")
async def test_early_scenario(background_tasks: BackgroundTasks):
    """Test endpoint to simulate early departure"""
    test_name = "Somnath"
    test_email = "somnathjogi20@gmail.com"
    
    # Simulate logging out at 4:30 PM with scheduled time at 5:00 PM
    logout_time = datetime.now().replace(hour=16, minute=30, second=0).strftime("%Y-%m-%d %H:%M:%S")
    login_time = datetime.now().replace(hour=9, minute=0, second=0).strftime("%Y-%m-%d %H:%M:%S")
    scheduled_check_out = "17:00:00"
    
    _, _, is_early, early_minutes = calculate_delay_minutes(logout_time, scheduled_check_out)
    total_working_minutes = calculate_working_minutes(login_time, logout_time)
    
    background_tasks.add_task(
        send_logout_email, 
        test_name, 
        test_email, 
        login_time,
        logout_time,
        scheduled_check_out,
        is_early,
        early_minutes,
        total_working_minutes
    )
    
    return {
        "message": "Early departure scenario test completed!",
        "scheduled_check_out": scheduled_check_out,
        "logout_time": logout_time,
        "is_early": is_early,
        "early_minutes": early_minutes,
        "total_working_minutes": total_working_minutes
    }

# ------------------------------------------
# Get all employees and attendance records
# ------------------------------------------
@app.get("/employees/")
async def get_employees():
    return JSONResponse(content=employees_db)

@app.get("/attendance-records/")
async def get_attendance_records():
    return JSONResponse(content=attendance_records)

# ------------------------------------------
# Clear all employees (for testing)
# ------------------------------------------
@app.delete("/employees/clear")
async def clear_employees():
    """Clear all employees (for testing purposes)"""
    global employees_db, attendance_records
    employees_db.clear()
    attendance_records.clear()
    return {"message": "All employees and attendance records cleared successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)