import io
import streamlit as st

from src.ui.base_layout import style_background_dashboard, style_base_layout

from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from PIL import Image
import numpy as np
from src.pipelines.face_pipeline import predict_attendance, get_face_embeddings, train_classifier
from src.pipelines.voice_pipeline import get_voice_embedding
from src.database.db import get_all_students, create_student, get_student_subjects, get_student_attendance, unenroll_student_to_subject
import time

from src.components.dialog_enroll import enroll_dialog
from src.components.subject_card import subject_card

def student_dashboard():
    student_data = st.session_state.student_data
    student_id = student_data['student_id']
    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')
    with c1:
        header_dashboard()
    with c2:
        with st.container(key="student-welcome-title"):
            st.subheader(f"""Welcome, {student_data['name']} """)
        if st.button("Logout", type='secondary', key='loginbackbtn', shortcut="control+backspace"):
            st.session_state['is_logged_in'] = False
            del st.session_state.student_data 
            st.rerun()


    st.space()

    c1, c2 =st.columns(2)
    with c1:
        with st.container(key="student-subjects-title"):
            st.header('Your Enrolled Subjects')
    with c2:
        if st.button('Enroll in Subject', type='primary', width='stretch'):
            enroll_dialog()


    st.divider()


    with st.spinner('Loading your enrolled subjects..'):
        subjects = get_student_subjects(student_id)
        logs = get_student_attendance(student_id)

    stats_map = {}

    for log in logs:
        sid = log['subject_id']

        if sid not in stats_map:
            stats_map[sid] = {"total":0, "attended": 0}

        stats_map[sid]['total'] +=1

        if log.get('is_present'):
            stats_map[sid]['attended'] += 1


    cols = st.columns(2)
    for i, sub_node in enumerate(subjects):
        sub = sub_node['subjects']
        sid = sub['subject_id']


        stats = stats_map.get(sid,{"total":0, "attended": 0} )
        def unenroll_button():
                if st.button("Unenroll from this course", key=f"unenroll_{student_id}_{sid}", type='tertiary', width='stretch', icon=':material/delete_forever:'):
                    unenroll_student_to_subject(student_id, sid)
                    st.toast(f'Unenrolled from {sub['name']} successfully!')
                    st.rerun()

        with cols[i % 2]:

            subject_card(
                name = sub['name'],
                code =sub['subject_code'],
                section = sub['section'],
                stats = [
                    ('📅', 'Total', stats['total']),
                    ('✅', 'Attended', stats['attended']),
                ],
                stats_color="#2D2D36",
                footer_callback=unenroll_button
            )
    footer_dashboard()


def student_screen():


    style_background_dashboard()
    style_base_layout()


    if "student_data" in st.session_state:
        student_dashboard()
        return
    
    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')
    with c1:
        header_dashboard()
    with c2:
        if st.button("Go back to Home", type='secondary', key='loginbackbtn', shortcut="control+backspace"):
            st.session_state['login_type'] = None
            st.rerun()

    with st.container(key="student-login-title"):
        st.header('Login using FaceID', text_alignment='center')
    st.space()
    st.space()
    
    photo_source = st.camera_input("Position your face in the center")

    registration_photo_key = "student_registration_photo"
    registration_photo = st.session_state.get(registration_photo_key)

    if photo_source is None:
        st.session_state.pop(registration_photo_key, None)
    else:
        photo_bytes = photo_source.getvalue()
        if registration_photo != photo_bytes:
            st.session_state.pop(registration_photo_key, None)
            img = np.array(
                Image.open(io.BytesIO(photo_bytes)).convert("RGB")
            )

            with st.spinner('AI is scanning..'):
                detected, _, num_faces = predict_attendance(img)

                if num_faces == 0:
                    st.warning('Face not found!')
                elif num_faces > 1:
                    st.warning('Multiple faces found')
                elif detected:
                    student_id = list(detected.keys())[0]
                    all_students = get_all_students()
                    student = next(
                        (
                            s for s in all_students
                            if str(s.get('student_id')) == str(student_id)
                        ),
                        None,
                    )

                    if student:
                        st.session_state.is_logged_in = True
                        st.session_state.user_role = 'student'
                        st.session_state.student_data = student
                        st.toast(f'Welcome Back {student['name']}')
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error(
                            "Your face was recognized, but its student profile could not be "
                            "loaded. Please check that the profile is still in the database."
                        )
                else:
                    st.session_state[registration_photo_key] = photo_bytes

    registration_photo = st.session_state.get(registration_photo_key)
    if registration_photo is not None:
        st.info('Face not recognized! You might be a new student!')
        with st.container(border=True):
            with st.container(key="student-registration-title"):
                st.header('Register new Profile')
            with st.form("student-registration-form", border=False):
                new_name = st.text_input(
                    "Enter your name",
                    placeholder='E.g. Hamza Rizvi',
                    key="student_registration_name",
                )

                with st.container(key="voice-enrollment-title"):
                    st.subheader('Optional : Voice Enrollment')
                st.info("Enroll your for voice only attendance")

                audio_data = None
                try:
                    with st.container(key="voice-enrollment-prompt"):
                        audio_data = st.audio_input(
                            'Record a short phrase like I am present, My name is Akash.',
                            key="student_registration_audio",
                        )
                except Exception:
                    st.error('Audio Data failed!')

                create_account = st.form_submit_button(
                    'Create Account',
                    type='primary',
                )

            if create_account:
                if new_name.strip():
                    with st.spinner('Creating profile..'):
                        img = np.array(
                            Image.open(io.BytesIO(registration_photo)).convert("RGB")
                        )
                        encodings = get_face_embeddings(img)
                        if encodings:
                            face_emb = encodings[0].tolist()

                            voice_emb = None
                            if audio_data is not None:
                                audio_bytes = audio_data.getvalue()
                                if not audio_bytes:
                                    st.warning(
                                        "No voice recording was captured. Creating your face "
                                        "profile without voice enrollment."
                                    )
                                else:
                                    voice_emb = get_voice_embedding(audio_bytes)
                                    if voice_emb is None:
                                        st.warning(
                                            "Voice enrollment failed. Creating your face "
                                            "profile without voice enrollment."
                                        )

                            try:
                                response_data = create_student(
                                    new_name.strip(),
                                    face_embedding=face_emb,
                                    voice_embedding=voice_emb,
                                )
                            except Exception as error:
                                st.error(f"Could not save the student profile: {error}")
                                return

                            if response_data:
                                train_classifier()
                                st.session_state.pop(registration_photo_key, None)
                                st.session_state.is_logged_in = True
                                st.session_state.user_role = 'student'
                                st.session_state.student_data = response_data[0]
                                st.toast(f'Profile Created! Hi {new_name.strip()}!')
                                time.sleep(1)
                                st.rerun()
                            else:
                                st.error(
                                    "The student profile was not returned after saving. "
                                    "Please check the database response and try again."
                                )
                        else:
                            st.error(
                                "Could not capture your facial features. Please retake your "
                                "photo in good lighting."
                            )
                else:
                    st.warning('Please enter your name!')


        
    footer_dashboard()