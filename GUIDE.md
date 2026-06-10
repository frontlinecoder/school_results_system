# ====================================================================
# SCHOOL RESULTS MANAGEMENT SYSTEM — COMPLETE GUIDE
# St. Lawrence Academy
# Developed by: Zacharia Achien Dutic  |  Contact: +211928614674
# ====================================================================

## PART 1 — FILE STRUCTURE & WHAT EVERY FILE DOES

```
school_results_system/
│
├── main.py               ← START HERE — run this to launch the app
├── gui.py                ← All screens and buttons (the user interface)
├── config.py             ← ALL settings (grades, comments, colours, paths)
├── processor.py          ← Calculates totals, averages, grades, positions
├── grading.py            ← Converts marks to letter grades (A/B/C/D/F)
├── ranking.py            ← Assigns positions 1, 2, 3 … to students
├── annual.py             ← Saves and retrieves multi-term averages
├── reports.py            ← Generates all PDFs and the ranked Excel file
├── validators.py         ← Checks data is valid before processing
├── utils.py              ← Small helper functions used everywhere
├── student_manager.py    ← Add/edit/delete students per class
├── subject_manager.py    ← Add/edit/delete exam subjects
├── marks_manager.py      ← Saves and loads marks entered by teachers
│
├── requirements.txt      ← Python libraries needed (install once)
│
├── assets/               ← Place your school images here
│   ├── school_logo.png          (school crest / logo)
│   ├── school_stamp.png         (official rubber stamp scan)
│   ├── class_teacher_signature.png
│   └── head_teacher_signature.png
│
├── data/                 ← All data is stored here automatically
│   ├── subjects.json            (list of exam subjects)
│   ├── students/
│   │   ├── Primary1.xlsx
│   │   ├── Primary2.xlsx  …     (one file per class, auto-created)
│   └── 2026/
│       ├── Term1/
│       │   └── Primary4/
│       │       ├── English.xlsx
│       │       ├── Mathematics.xlsx …
│       │       └── term_averages.csv
│       ├── Term2/ …
│       └── Term3/ …
│
├── output/               ← All generated files appear here
│   ├── Report_Cards/
│   │   ├── Primary4_Term1_JohnDoe.pdf …
│   ├── Merit_List.pdf
│   ├── Class_Statistics.pdf
│   ├── Ranked_Results.xlsx
│   └── Marks_Sheet.xlsx
│
└── templates/
    └── sample_template.xlsx   ← Example Excel file for the upload method
```

---

## PART 2 — SETUP ON A WINDOWS COMPUTER

### Step 1 — Install Python

1. Open a browser and go to: https://www.python.org/downloads/
2. Click "Download Python 3.12" (or the latest 3.x version)
3. Run the installer.
   - **IMPORTANT:** On the first screen, tick the checkbox that says
     **"Add Python to PATH"** before clicking Install.
4. Click "Install Now" and wait for it to finish.
5. To verify, open Command Prompt and type:
   ```
   python --version
   ```
   You should see something like: `Python 3.12.4`

---

### Step 2 — Copy the Application Files

1. Copy the `school_results_system` folder to any location on the computer.
   Recommended: `C:\Users\YourName\Desktop\school_results_system\`
   (or on a USB drive for portability).

---

### Step 3 — Install Required Libraries

1. Open Command Prompt (press Windows key + R, type `cmd`, press Enter).
2. Navigate to the application folder:
   ```
   cd C:\Users\YourName\Desktop\school_results_system
   ```
3. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
4. Wait for all packages to download and install.
   You only need to do this ONCE per computer.

---

### Step 4 — Add School Assets (Optional but Recommended)

1. Scan or photograph:
   - School logo / crest (as a PNG file)
   - Head teacher's signature (on white paper, scanned)
   - Class teacher's signature
   - School rubber stamp
2. Rename the files exactly as listed below and copy them into the `assets/` folder:
   - `school_logo.png`
   - `school_stamp.png`
   - `class_teacher_signature.png`
   - `head_teacher_signature.png`

   **NOTE:** If images are missing, the application continues working —
   it just won't show those images on the report cards.

---

### Step 5 — Launch the Application

Double-click `main.py`, or open Command Prompt and run:
```
python main.py
```

The application window will open.

---

### Step 6 — Create a Desktop Shortcut (Optional)

1. Right-click `main.py` → Send to → Desktop (create shortcut)
2. Right-click the shortcut → Properties → Change Icon
   (to give it a nice icon)

---

## PART 3 — HOW TO USE THE APPLICATION (Full Workflow)

### Method A — Direct Marks Entry (Recommended for daily use)

This method lets teachers enter marks directly without creating Excel files.

**Step 1: Add Students**
1. Click **Student Management** on the main menu.
2. Select the class (e.g. Primary 4) from the dropdown.
3. Type a student's full name in the "Student Name" box.
4. Click **Add Student**.
5. Repeat for all students in the class.
6. Click **← Back to Menu** when done.

**Step 2: Check Subjects (Optional)**
1. Click **Subject Management**.
2. The default subjects are: English, Mathematics, Science, SST, CRE.
3. To add a subject: type the name and click **Add Subject**.
4. To rename a subject: select it in the list, type the new name, click **Rename**.
5. To remove a subject: select it and click **Remove**.
6. Click **← Back to Menu** when done.

**Step 3: Enter Marks**
1. Click **Marks Entry** on the main menu.
2. Select the **Class**, **Term**, and **Year** at the top.
3. Click **▶ Load Grid**.
4. A spreadsheet-style table appears with students as rows and subjects as columns.
5. Click on any mark cell and type the student's mark (0–100).
6. Press **Tab** to move to the next subject, or **Enter** to move down to the next student.
7. The system validates marks as you type — invalid entries are highlighted.
8. Click **💾 Save Now** when finished entering a section.
9. The system also auto-saves every 30 seconds automatically.

**Step 4: Check the Dashboard**
1. Click **Results Dashboard** on the main menu.
2. Select the Class, Term, and Year.
3. Click **▶ Load Stats**.
4. You will see: total students, class average, highest average, lowest average, top student.

**Step 5: Generate All Reports**
1. On the Main Menu, click **Generate Reports (from stored marks)**.
2. Select the Class, Term, and Year.
3. Click **Generate Reports**.
4. Wait for the progress bar to complete.
5. A success message will tell you where the files are saved.

Files generated:
- `output/Report_Cards/` — One PDF per student
- `output/Merit_List.pdf` — Class ranking list
- `output/Class_Statistics.pdf` — Class performance summary
- `output/Ranked_Results.xlsx` — Excel file with all results sorted by position

---

### Method B — Excel File Upload

Use this if you already have results in an Excel file.

1. Prepare an Excel workbook with two sheets:
   - **Sheet "Info"** — Four rows: School, Class, Term, Year
   - **Sheet "Results"** — Columns: Student Name, then one column per subject
   (See `templates/sample_template.xlsx` for an example)

2. On the main menu, click **Upload Excel File**.
3. Select the correct class from the dropdown.
4. Click **📁 Browse Excel File** and select your workbook.
5. Click **Validate & Generate All Reports**.
6. The system validates your data first and shows any errors.
7. If everything is correct, all reports are generated automatically.

---

## PART 4 — REPORT CARD CONTENTS

Each student's PDF report card includes:

| Section              | Description                                      |
|----------------------|--------------------------------------------------|
| School Logo          | Printed at the top (if image is in assets/)      |
| School Name          | As set in config.py                              |
| Academic Year, Class, Term | From the input data                        |
| Student Name         | Full name                                        |
| Class Position       | e.g. 3 / 45                                      |
| Marks Table          | Subject, Marks, Grade for each subject           |
| Total Marks          | Sum of all subjects                              |
| Average              | Average across all subjects                      |
| Teacher's Comment    | Auto-generated based on average                  |
| Promotion Status     | "PROMOTED TO PRIMARY X" (not shown for Primary 8)|
| Annual Summary       | Term 1, Term 2, Term 3, Annual averages          |
| Signatures           | Class teacher, Head teacher (from assets/)       |
| School Stamp         | (from assets/)                                   |

---

## PART 5 — GRADING SCALE (configurable)

Open `config.py` to change these values:

| Mark Range | Grade |
|------------|-------|
| 80–100     | A     |
| 70–79      | B     |
| 60–69      | C     |
| 50–59      | D     |
| Below 50   | F     |

---

## PART 6 — TEACHER COMMENTS (configurable)

| Average Range | Comment                                     |
|---------------|---------------------------------------------|
| ≥ 85          | "Excellent performance. Keep it up."        |
| 75–84         | "Very good work. Continue improving."       |
| 65–74         | "Good effort. More practice needed."        |
| 50–64         | "Fair performance. Work harder."            |
| Below 50      | "Needs significant improvement."            |

To change these, edit the `COMMENTS_SCALE` list in `config.py`.

---

## PART 7 — HOW TO MODIFY KEY SETTINGS

### Change the school name:
Open `config.py`, find:
```python
SCHOOL_NAME = "St. Lawrence Academy"
```
Change it to your school name.

### Change grading scale:
Open `config.py`, find `GRADING_SCALE` and edit the numbers.

### Change teacher comments:
Open `config.py`, find `COMMENTS_SCALE` and edit the text.

### Change auto-save interval:
Open `config.py`, find:
```python
AUTO_SAVE_INTERVAL = 30
```
Change 30 to the number of seconds between auto-saves.

### Add or remove subjects permanently (as defaults):
Open `config.py`, find `DEFAULT_SUBJECTS` and add/remove items.
Or use the Subject Management screen inside the app.

---

## PART 8 — TEACHER TRAINING GUIDE

### Session 1: Introduction (30 minutes)

**Goal:** Teachers understand what the system does.

1. Explain that this system replaces manual mark books and hand-written report cards.
2. Show the main menu and explain each section.
3. Show a completed sample report card (print one from the sample data).
4. Explain what data teachers need to enter (just student names and marks).
5. Emphasise: the system calculates grades, positions, and comments automatically.

---

### Session 2: Student Management (20 minutes)

**Practice exercise:**
- Open the app → Student Management
- Select "Primary 4"
- Add 5 sample student names
- Practice editing a name
- Practice deleting a name
- Check the count updates correctly

**Common mistakes to watch for:**
- Typing names with extra spaces (the app trims these automatically)
- Adding the same name twice (the app prevents duplicates)
- Forgetting to select the correct class before adding students

---

### Session 3: Marks Entry (45 minutes)

**Practice exercise:**
- Open Marks Entry
- Select the correct class, term, and year
- Click Load Grid
- Enter marks for 5 students across all subjects
- Practice using Tab to move between subjects
- Practice using Enter to move to the next student
- Click Save Now
- Deliberately enter an invalid mark (e.g. 150) to see the error message

**Key points to emphasise:**
- Marks must be between 0 and 100
- Blank marks are allowed (they generate a warning when generating reports)
- The system saves automatically every 30 seconds
- Teachers can come back later and continue entering marks — data is not lost

---

### Session 4: Generating Reports (30 minutes)

**Practice exercise:**
- After entering marks, click Results Dashboard
- Discuss the statistics shown
- Return to the main menu
- Click Generate Reports (from stored marks)
- Select the correct class, term, year
- Click Generate Reports
- Open the output/ folder and view the generated PDFs
- Open the Merit_List.pdf and discuss the ranking

**Key points:**
- Reports can be re-generated at any time (they overwrite previous files)
- All PDFs are ready to print immediately
- The Excel file (Ranked_Results.xlsx) can be shared by email

---

### Session 5: Troubleshooting Guide for Teachers

| Problem | Solution |
|---------|----------|
| "No students found" | Go to Student Management and add students for the selected class |
| "No subject mark files found" | Enter marks first in the Marks Entry screen |
| Mark cell turns red | The entered value is not a valid number or is outside 0–100 |
| Report cards have no logo | Place school_logo.png in the assets/ folder |
| App doesn't open | Run: `python main.py` from Command Prompt in the app folder |
| Old data from last term showing | Check that Term and Year are set correctly in the selectors |
| Promotion text wrong | The class level is determined from the class name — ensure class is named "Primary N" |
| PDF looks blank | Check that marks are actually saved (click Save Now before generating) |

---

### Quick Reference Card for Teachers

Print this and stick it near the computer:

```
DAILY WORKFLOW:
1. Open the app: double-click main.py (or run python main.py)
2. Student Management → Add any new students
3. Marks Entry → Select class/term/year → Load Grid → Type marks → Save Now
4. Repeat step 3 for all subjects
5. Results Dashboard → Check statistics
6. Main Menu → Generate Reports → Select class/term/year → Generate
7. Open output/ folder and print the PDFs

IMPORTANT RULES:
- Marks must be 0 to 100 only
- Enter the CORRECT class, term, and year every time
- Click Save Now after entering each batch of marks
- Back up the data/ folder regularly (copy to USB or email to yourself)
```

---

## PART 9 — BACKUP AND DATA SAFETY

### Where is my data?
All data is in the `data/` folder inside the application directory.

### How to back up data:
1. Copy the entire `data/` folder to a USB drive or Google Drive.
2. Do this at the end of every term.
3. Label the backup: e.g. `Backup_Primary4_Term1_2026`

### How to restore from backup:
1. Copy the backed-up `data/` folder back into the application directory.
2. Overwrite the existing `data/` folder.

### How to move the app to a new computer:
1. Copy the entire `school_results_system/` folder to the new computer.
2. Install Python and run `pip install -r requirements.txt` once.
3. The app runs exactly as before, with all data intact.

---

## PART 10 — FREQUENTLY ASKED QUESTIONS

**Q: Can I use this for multiple classes at the same time?**
A: Yes. Each class has its own student list and its own marks files. Switch between classes using the class dropdown in each screen.

**Q: Can I process Term 2 without having Term 1 data?**
A: Yes. The system handles missing terms gracefully. Annual averages are calculated from whatever terms are available.

**Q: What happens if I make a mistake in the marks?**
A: Go back to Marks Entry, correct the mark, save, then regenerate the reports. The new reports will overwrite the old ones.

**Q: Can I add more subjects?**
A: Yes. Go to Subject Management → Add Subject. The system automatically includes any new subject in the marks grid and report cards.

**Q: Can Primary 8 reports show a promotion line?**
A: No. The system is designed so that Primary 8 report cards never show a promotion line (they graduate, not promote).

**Q: How many students can the system handle?**
A: There is no fixed limit. It has been designed to handle up to 100+ students per class efficiently.

**Q: The PDF report cards look plain — can I add colours?**
A: Yes. Open `reports.py` and look for the colour variables at the top (NAVY, GREEN, etc.). You can change these hex colour codes. However, this requires basic Python knowledge.

**Q: Can I use this without internet?**
A: Yes. The application works entirely offline. No internet connection is needed.

---

*End of Guide*
*School Results Management System v2.0*
*Licensed to: St. Lawrence Academy*
*Developed by: Zacharia Achien Dutic | +211928614674*
