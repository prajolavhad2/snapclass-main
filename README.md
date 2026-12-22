# SnapClass

SnapClass is a Streamlit attendance app for teachers and students. It uses face
recognition to help identify students in classroom photos and offers optional
voice enrollment for audio-based attendance. Teachers can manage subjects,
review attendance, and share enrollment links or QR codes with students.

- **Live application:** https://snapclassatten.streamlit.app/

## Features

### Students

- Create a student profile with a name and a face captured through the camera.
- Optionally record a voice sample during registration.
- Sign in by matching a camera photo against the student's stored face profile.
- Join a subject with its enrollment code or a teacher's shared link.
- Review attendance and manage enrolled subjects.

### Teachers

- Register and sign in with a username and password.
- Create and manage subjects.
- Share subject enrollment links and QR codes.
- Analyze classroom photos for face-based attendance.
- Record classroom audio for voice-based attendance.
- Review attendance records by subject and session.

## How it works

The Streamlit app captures images and audio in the browser and processes them
through the pipelines in `src/pipelines/`. The face pipeline uses dlib face
detection and descriptors, with a scikit-learn SVM for identification when
multiple student profiles are available. The voice pipeline creates speaker
embeddings with Resemblyzer and processes classroom recordings to identify
enrolled students.

Student profiles and attendance data are stored in Supabase. Teacher passwords
are hashed with bcrypt before storage. Face and voice embeddings are biometric
data: only enroll people with their knowledge and consent, restrict database
access, and follow applicable privacy and data-retention requirements.

## Project structure

```text
.
├── app.py                       # Streamlit entry point and page routing
├── requirements.txt             # Python dependencies
├── src/
│   ├── components/              # Reusable UI, dialogs, and attendance results
│   ├── database/                # Supabase client and database operations
│   ├── pipelines/               # Face and voice recognition
│   ├── screens/                 # Home, student, and teacher screens
│   └── ui/                      # Shared page styling
├── supabase/                    # Supabase project resources, if configured
└── tests/                       # Automated tests
```

## Requirements

- Python and pip
- A Supabase project
- A camera and microphone for the corresponding attendance features
- A modern browser that grants camera and microphone access

Camera and microphone access generally requires HTTPS when deployed; localhost
is treated as a secure context by modern browsers.

## Run locally

1. Clone the repository and open its root directory:

   ```powershell
   git clone https://github.com/prajolavhad2/snapclass-main.git
   cd snapclass-main
   ```

2. Create and activate a virtual environment (PowerShell):

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install the project dependencies:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

   Face-recognition dependencies such as dlib can require platform-specific
   build support. If installation fails, use a Python/platform combination
   supported by the dependency wheels and consult the package installation
   instructions for that platform.

4. Configure the Supabase credentials as described below.

5. Start the app:

   ```powershell
   streamlit run app.py
   ```

   Open the local URL printed by Streamlit.

## Supabase configuration

The app reads `SUPABASE_URL` and `SUPABASE_KEY` from Streamlit secrets. For
local development, create `.streamlit/secrets.toml` in the project root:

```toml
SUPABASE_URL = "https://your-project.supabase.co"
SUPABASE_KEY = "your-supabase-api-key"
```

Do not commit this file or put credentials in source code. It is excluded from
Git by `.gitignore`. In Streamlit Community Cloud, add the same two values to
the app's **Settings → Secrets**.

The application expects the following Supabase tables and fields (including
the foreign-key relationships used by the app):

| Table              | Fields used by the application                                |
| ------------------ | ------------------------------------------------------------- |
| `teachers`         | `teacher_id`, `username`, `password`, `name`                  |
| `students`         | `student_id`, `name`, `face_embedding`, `voice_embedding`     |
| `subjects`         | `subject_id`, `subject_code`, `name`, `section`, `teacher_id` |
| `subject_students` | `student_id`, `subject_id`                                    |
| `attendance_logs`  | `student_id`, `subject_id`, `timestamp`, `is_present`         |

Use generated primary keys for the corresponding `*_id` fields. Configure
foreign keys between subjects and teachers, enrollment rows and their students
and subjects, and attendance rows and their students and subjects. The
application repository does not currently provide database migrations; create
and configure the schema in your Supabase project before running the app.

Configure Supabase Row Level Security and policies appropriate for your
deployment. Keep privileged keys server-side and never expose them in browser
code or commit them to Git.

## Run tests

From the project root, run:

```powershell
python -m unittest discover -s tests -v
```

## Deployment

The repository includes a root-level `requirements.txt` for dependency
installation by Streamlit Community Cloud. Connect the GitHub repository to
Streamlit Community Cloud, select `app.py` as the main file, and configure
`SUPABASE_URL` and `SUPABASE_KEY` in the app's Secrets settings. Verify that
the Supabase schema and access policies are in place, then deploy.
