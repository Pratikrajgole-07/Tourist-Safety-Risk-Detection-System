# TourTrace AI – Tourist Safety & Risk Detection System

## 🌍 Project Overview

TourTrace AI is a web-based Tourist Safety and Risk Detection System designed to improve tourist safety through digital identity management and geographical risk awareness.

The system allows tourists to register, generate a unique digital tourist identity using a QR code, and access information about geographical risk zones. It classifies locations into Low, Medium, and High risk categories to help tourists identify potentially unsafe areas.

## 🎯 Objectives

- Develop a user-friendly tourist registration platform.
- Generate unique digital tourist IDs with QR codes.
- Identify and classify geographical risk zones.
- Provide location-based risk awareness.
- Improve tourist safety through geographical information and alerts.

## ✨ Key Features

- **Tourist Registration:** Register tourist details through a web interface.
- **Digital Tourist Identity:** Generate a unique tourist ID.
- **QR Code Generation:** Create QR codes for digital tourist identification.
- **Risk Zone Detection:** Identify potentially risky geographical locations.
- **Risk Classification:** Classify areas into Low, Medium, and High risk levels.
- **Interactive Map:** Display geographical risk zones.
- **Database Management:** Store tourist information, locations, alerts, and risk zone details.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | Backend framework and API development |
| SQLite | Database management |
| HTML | Webpage structure |
| CSS | User interface styling |
| JavaScript | Frontend functionality |
| QR Code | Digital tourist identification |
| Uvicorn | Running the FastAPI application |

## 🏗️ System Architecture

The system consists of three main components:

1. **Frontend:** Provides the user interface for tourist registration and safety information.
2. **Backend:** Processes requests and handles application logic using FastAPI.
3. **Database:** Stores tourist details, risk zones, locations, and alerts using SQLite.

## ⚙️ Installation and Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/TourTrace-AI-Tourist-Safety-System.git
```

### Step 2: Navigate to the Project

```bash
cd TourTrace-AI-Tourist-Safety-System
```

### Step 3: Create Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate Virtual Environment

For Windows:

```bash
venv\Scripts\activate
```

### Step 5: Install Dependencies

```bash
pip install -r backend/requirements.txt
```

### Step 6: Run the Application

```bash
cd backend
uvicorn main:app --reload
```

### Step 7: Open in Browser

```text
http://127.0.0.1:8000
```

## 🗄️ Database

The project uses SQLite as its database.

The database stores:
- Tourist information
- Tourist locations
- Risk zones
- Safety alerts
- Incident reports
- Officer details

## 🚀 Future Enhancements

- Real-time GPS tracking.
- AI-based geographical risk prediction.
- Emergency SOS notification system.
- Integration with police and emergency services.
- Blockchain-based digital tourist identity.
- Mobile application for tourists.

## 👩‍💻 Project Information

**Project Name:** TourTrace AI – Tourist Safety & Risk Detection System

**Domain:** Artificial Intelligence and Web Development

**Technologies:** Python, FastAPI, SQLite, HTML, CSS, JavaScript

**Purpose:** To improve tourist safety through digital identification and geographical risk awareness.

## 📜 License

This project is developed for educational and academic purposes.