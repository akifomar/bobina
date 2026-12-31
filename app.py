import os
import shutil
import tempfile
import streamlit as st

from bobina import (
    QUALITY_PRESETS,
    __version__,
    download_media,
    format_size,
    get_tool_status,
    is_valid_url,
)

DOWNLOADS_DIR = os.path.expanduser("~/Downloads")
BROWSER_WARN_BYTES = 100 * 1024 * 1024  # 100 MB
BROWSER_MAX_BYTES = 200 * 1024 * 1024  # 200 MB

st.set_page_config(
    page_title="Bobina — Video & Audio Downloader",
    page_icon="🎞️",
    layout="centered",
)

with st.sidebar:
    st.markdown("### 🎞️ Bobina")
    st.caption(f"v{__version__} · *reel* (es/it/pt)")
    st.divider()

    quality = st.selectbox(
        "Quality",
        options=list(QUALITY_PRESETS.keys()),
        index=1,
        help="Defaults to QuickTime-friendly 1080p H.264. Choose a resolution cap or MP3 audio.",
    )

    save_mode = st.radio(
        "Save destination",
        options=["Browser download", "Save directly to ~/Downloads"],
        index=0,
        help="Use 'Save directly to ~/Downloads' for long videos or livestreams.",
    )

    st.divider()
    st.markdown("**Engine status**")
    status = get_tool_status()
    for tool_name, path in status.items():
        if path:
            st.markdown(f"- `{tool_name}`: Ready")
        else:
            st.markdown(f"- `{tool_name}`: Missing")

st.title("🎞️ Bobina")
st.caption("Paste a video link, pick a quality, and grab the file cleanly.")

url = st.text_input(
    "Video URL",
    placeholder="https://www.youtube.com/watch?v=...",
)

if st.button("Download", type="primary", use_container_width=True):
    cleaned_url = url.strip()
    if not cleaned_url:
        st.warning("Please paste a link first.")
    elif not is_valid_url(cleaned_url):
        st.warning("Please enter a valid http:// or https:// URL.")
    else:
        st.session_state.pop("last_media", None)
        if save_mode == "Save directly to ~/Downloads":
            try:
                with st.spinner("Downloading directly to ~/Downloads..."):
                    res = download_media(cleaned_url, DOWNLOADS_DIR, quality=quality)
                st.session_state["last_media"] = {
                    "mode": "disk",
                    "title": res.title,
                    "filepath": res.filepath,
                    "size": res.size_bytes,
                    "ext": res.extension,
                }
            except Exception as exc:
                st.error(f"Something went wrong: {exc}")
        else:
            tmpdir = tempfile.mkdtemp(prefix="bobina_")
            try:
                with st.spinner("Downloading... this may take a minute."):
                    res = download_media(cleaned_url, tmpdir, quality=quality)
                    if res.size_bytes > BROWSER_MAX_BYTES:
                        st.warning(
                            f"**{res.title}** is {format_size(res.size_bytes)}, which exceeds the "
                            f"{format_size(BROWSER_MAX_BYTES)} safe browser-buffer limit. "
                            "Switch Save destination to **Save directly to ~/Downloads** and retry."
                        )
                    else:
                        with open(res.filepath, "rb") as fh:
                            data = fh.read()
                        st.session_state["last_media"] = {
                            "mode": "browser",
                            "title": res.title,
                            "file_name": os.path.basename(res.filepath),
                            "bytes": data,
                            "size": res.size_bytes,
                            "ext": res.extension,
                            "mime_type": res.mime_type,
                        }
            except Exception as exc:
                st.error(f"Something went wrong: {exc}")
            finally:
                shutil.rmtree(tmpdir, ignore_errors=True)

last_media = st.session_state.get("last_media")
if last_media:
    ext_label = last_media["ext"].upper() if last_media.get("ext") else "FILE"
    size_label = format_size(last_media["size"])

    if last_media["mode"] == "disk":
        st.success(f"**{last_media['title']}** saved ({ext_label}, {size_label})")
        st.code(last_media["filepath"], language=None)
    else:
        st.success(f"**{last_media['title']}** is ready ({ext_label}, {size_label})")
        if last_media["size"] > BROWSER_WARN_BYTES:
            st.info(
                "Large file buffered in memory. For future long videos, use "
                "**Save directly to ~/Downloads**."
            )
        st.download_button(
            label=f"📥 Save {ext_label} to your computer",
            data=last_media["bytes"],
            file_name=last_media["file_name"],
            mime=last_media["mime_type"],
            use_container_width=True,
        )
        if st.button("Clear buffered download", use_container_width=True):
            st.session_state.pop("last_media", None)
            st.rerun()
