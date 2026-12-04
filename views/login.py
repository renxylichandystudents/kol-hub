"""Layar 1 — Login & Pilih Role. Akun hanya didaftarkan oleh Super User."""
import streamlit as st

from lib import auth, ui

st.markdown("<style>section[data-testid='stSidebar']{display:none}</style>", unsafe_allow_html=True)

left, right = st.columns([1.05, 1], gap="large")
with left:
    st.markdown(
        "<div style='background:#111a33;border-radius:18px;padding:2.2rem 2rem;color:#e6ebf5;min-height:440px'>"
        "<div class='kh-brand'><div class='kh-logo'>KH</div><div><b>KOL Hub</b><small>Digital Marketing · Mitra10</small></div></div>"
        "<h3 style='color:#fff;margin-top:1.2rem'>Kelola KOL & Portal News dari hulu ke hilir</h3>"
        "<p style='color:#b9c5e0'>Baca kebutuhan toko & percakapan media sosial, pilih KOL berbasis data, ajukan & setujui campaign, "
        "cetak Form RO, pantau tayang, ukur dampak ke traffic toko, hingga pembayaran.</p>"
        "<p style='color:#8ea0c6;font-size:.85rem;margin-top:2rem'>61 toko · 10 zona · Instagram & TikTok Mitra10 Official</p></div>",
        unsafe_allow_html=True)

with right:
    msg = st.session_state.pop("flash", None)
    if msg:
        st.info(msg)
    stage = st.session_state.get("login_stage", "cred")
    pending = st.session_state.get("pending_user")

    if st.session_state.get("_su_status") == "belum_dikonfigurasi":
        st.warning("Belum ada akun Super User. Tambahkan **SUPERUSER_EMAIL** dan **SUPERUSER_INITIAL_PASSWORD** di Secrets "
                   "Streamlit Cloud, lalu reboot app. Kata sandi awal wajib diganti saat login pertama.")

    if stage == "cred" or not pending:
        st.markdown("### Masuk")
        st.caption("Gunakan email kantor. Akun didaftarkan oleh Super User.")
        with st.form("login"):
            email = st.text_input("Email kantor", placeholder="nama@mitra10.co.id")
            pw = st.text_input("Kata sandi", type="password")
            ok = st.form_submit_button("Masuk", type="primary", use_container_width=True)
        if ok:
            u, err = auth.attempt_login(email, pw)
            if err:
                st.error(err)
            else:
                u = {k: v for k, v in u.items() if k not in ("password_hash", "totp_secret")}
                st.session_state["pending_user"] = u
                st.session_state["login_stage"] = "change_pw" if u["must_change_password"] else "role"
                st.rerun()
        rs = st.session_state.get("_reset_status")
        if rs == "direset":
            st.info("Kata sandi sudah direset dari Secrets. Masuk dengan sandi sementara, lalu buat sandi baru.")
        elif rs == "email_tidak_ditemukan":
            st.warning("RESET_PASSWORD_EMAIL di Secrets tidak cocok dengan akun mana pun.")
        with st.expander("Lupa kata sandi?"):
            st.markdown(
                "Kata sandi tersimpan terenkripsi, jadi tidak bisa dilihat — hanya bisa **direset**.\n\n"
                "**Pengguna biasa:** minta Super User membuka *Akses & Role* → pilih akun Anda → **Reset kata sandi**.\n\n"
                "**Super User (pemilik aplikasi):**\n"
                "1. Buka **share.streamlit.io** → aplikasi kol-hub → ⋮ → **Settings → Secrets**.\n"
                "2. Tambahkan dua baris:\n"
                "   `RESET_PASSWORD_EMAIL = \"email-anda@mitra10.co.id\"`\n"
                "   `RESET_PASSWORD_TEMP = \"sandi-sementara-buatan-anda\"`\n"
                "3. Klik **Save** (app restart otomatis), lalu masuk dengan sandi sementara itu dan buat sandi baru.\n"
                "4. Hapus kedua baris tadi dari Secrets.")
        if auth.sso_configured():
            sso_email = auth.sso_user_email()
            if sso_email:
                u = auth.find_user(sso_email)
                if u and u["is_active"] and u["roles"]:
                    st.session_state["pending_user"] = u
                    st.session_state["login_stage"] = "role"
                    st.session_state["sso"] = True
                    st.rerun()
                else:
                    st.error(f"{sso_email} belum didaftarkan oleh Super User.")
            st.button("Masuk dengan Google Workspace", on_click=st.login, use_container_width=True, icon=":material/account_circle:")

    elif stage == "change_pw":
        st.markdown("### Ganti kata sandi sementara")
        st.caption("Wajib saat login pertama. Minimal 10 karakter, huruf besar & kecil, dan angka.")
        with st.form("chpw"):
            p1 = st.text_input("Kata sandi baru", type="password")
            p2 = st.text_input("Ulangi kata sandi baru", type="password")
            ok = st.form_submit_button("Simpan", type="primary", use_container_width=True)
        if ok:
            probs = auth.password_problems(p1)
            if p1 != p2:
                st.error("Kata sandi tidak sama.")
            elif probs:
                st.error("Kata sandi harus: " + ", ".join(probs) + ".")
            else:
                auth.set_password(pending["id"], p1)
                st.session_state["login_stage"] = "role"
                st.rerun()

    if st.session_state.get("login_stage") == "role" and pending:
        roles = list(pending["roles"])
        if len(roles) == 1:
            auth.finish_login(pending, roles[0], "sso" if st.session_state.get("sso") else "password")
            st.rerun()
        st.markdown("### Pilih role")
        st.caption("Menu menyesuaikan role yang dipilih.")
        r = st.radio("Masuk sebagai", roles, format_func=ui.role_label)
        if st.button("Lanjut", type="primary", use_container_width=True):
            auth.finish_login(pending, r, "sso" if st.session_state.get("sso") else "password")
            st.rerun()

    if stage != "cred" and pending and st.button("Batal", key="cancel_login"):
        for k in ("pending_user", "login_stage", "sso"):
            st.session_state.pop(k, None)
        st.rerun()
