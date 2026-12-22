import streamlit as st

import segno
import io


@st.dialog("Share Class Link")
def share_subject_dialog(subject_name, subject_code):
    app_domain = "https://snapclassatten.streamlit.app/"
    join_url = f"{app_domain}?join-code={subject_code}"

    with st.container(key="share-class-link-content"):
        st.html("""
            <style>
                div[data-testid="stDialog"]:has(.st-key-share-class-link-content) h2,
                .st-key-share-class-link-content h2,
                .st-key-share-class-link-content h3 {
                    color: white !important;
                }
            </style>
        """)

        st.header("Scan to Join")

        qr = segno.make(join_url)

        out = io.BytesIO()

        qr.save(out, kind='png', scale=10, border=1)

        col1, col2 = st.columns(2)

        with col1:
            st.markdown('### Copy Link')
            st.code(join_url, language="text")
            st.code(subject_code, language="text")
            st.info('Copy this link to share on Whatsapp or Email')

        with col2:
            st.markdown('### Scan to Join')
            st.image(out.getvalue(), caption='QRCODE for class joining')

        