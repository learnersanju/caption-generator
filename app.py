"""ContentForge Streamlit UI — Week 4: Planner, Editable Table, Guardrails & Brand Voice."""

import json
from typing import Any, Dict, List

import pandas as pd
import streamlit as st

import content_calendar
import guardrails
import llm_client

st.set_page_config(
    page_title="ContentForge: Prompt-Powered Content Generator",
    page_icon="📅",
    layout="wide",
)


def parse_topics_input(raw_text: str) -> List[str]:
    """Parse newline- or comma-separated topics into a clean list."""
    tokens: List[str] = []
    for line in raw_text.splitlines():
        for part in line.split(","):
            cleaned = part.strip()
            if cleaned:
                tokens.append(cleaned)
    return tokens


def calendar_to_df(items: List[Dict[str, Any]]) -> pd.DataFrame:
    """Convert list of calendar JSON dicts into a DataFrame suitable for st.data_editor."""
    rows = []
    for item in items:
        tags = item.get("hashtags", [])
        tag_str = (
            " ".join(str(t).strip() for t in tags if str(t).strip())
            if isinstance(tags, list)
            else str(tags)
        )
        rows.append(
            {
                "day": str(item.get("day", "")),
                "type": str(item.get("type", "caption")),
                "topic": str(item.get("topic", "")),
                "text": str(item.get("text", "")),
                "hashtags": tag_str,
            }
        )
    return pd.DataFrame(rows, columns=["day", "type", "topic", "text", "hashtags"])


def _parse_hashtags_cell(raw_value: Any) -> List[str]:
    if isinstance(raw_value, list):
        tokens = [str(t).strip() for t in raw_value if str(t).strip()]
    else:
        if raw_value is None or (isinstance(raw_value, float) and pd.isna(raw_value)):
            text = ""
        else:
            text = str(raw_value)
        tokens = [tok.strip() for tok in text.replace(",", " ").split() if tok.strip()]
    return [tok if tok.startswith("#") else f"#{tok}" for tok in tokens]


def df_to_calendar_items(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Convert an edited DataFrame back to the validated calendar JSON list schema."""
    items: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        def _clean(val: Any, fallback: str = "") -> str:
            if val is None or (isinstance(val, float) and pd.isna(val)):
                return fallback
            return str(val).strip()

        items.append(
            {
                "day": _clean(row.get("day"), "Day"),
                "type": _clean(row.get("type"), "caption") or "caption",
                "topic": _clean(row.get("topic"), "General") or "General",
                "text": _clean(row.get("text"), ""),
                "hashtags": _parse_hashtags_cell(row.get("hashtags", "")),
            }
        )
    return items


def calendar_to_text(items: List[Dict[str, Any]]) -> str:
    """Format the calendar cleanly as a human-readable text export."""
    lines = ["ContentForge: Prompt-Powered Content Generator", "=" * 46, ""]
    for item in items:
        tags = " ".join(item.get("hashtags", []))
        lines.append(f"[{item['day']}] ({item['type']}) — {item['topic']}")
        lines.append(item["text"])
        if tags:
            lines.append(tags)
        lines.append("-" * 46)
    return "\n".join(lines)


if "calendar" not in st.session_state:
    st.session_state.calendar = content_calendar.load_calendar()
if "editor_version" not in st.session_state:
    st.session_state.editor_version = 0
if "guardrail_notice" not in st.session_state:
    st.session_state.guardrail_notice = ""

# --- Sidebar: Status, Brand Voice (Stretch Goal) & Guardrails ---
with st.sidebar:
    st.header("ContentForge Settings")

    try:
        llm_client.get_client()
        st.success("API key detected")
    except ValueError as err:
        st.error(str(err))

    st.subheader("Brand Voice (Stretch Goal)")
    brand_voice_preset = st.selectbox(
        "Quick preset",
        [
            "Custom / None",
            "Friendly developer mentor — clear, practical, zero corporate jargon",
            "Playful indie maker — witty, punchy, relatable behind-the-scenes energy",
            "Executive tech educator — crisp, insightful, LinkedIn-polished",
        ],
    )
    default_voice = "" if brand_voice_preset == "Custom / None" else brand_voice_preset
    brand_voice = st.text_area(
        "Brand voice instruction (included in prompts)",
        value=default_voice,
        placeholder="e.g., Warm, witty tech educator — concise and practical, never salesy",
        height=85,
    )

    st.divider()
    st.subheader("Active Guardrails")
    st.caption(
        f"Checks inputs and generated posts against {len(guardrails.BANNED_WORDS)} "
        "banned words/phrases using whole-word matching."
    )
    with st.expander("View banned-words list"):
        st.write(", ".join(guardrails.BANNED_WORDS))


st.title("📅 ContentForge: Prompt-Powered Content Generator")
st.caption("Plan, edit, guard, regenerate, and export a structured multi-day social media calendar.")

tab_planner, tab_voice_compare = st.tabs(
    ["Calendar Planner & Editor", "Brand Voice Before / After"]
)

with tab_planner:
    with st.form("planner_form"):
        topics_raw = st.text_area(
            "Enter topics (one per line or comma-separated)",
            value="Morning productivity routines\nPython tips for beginners\nBehind the scenes of an AI internship\nWeekend recharge ideas",
            height=135,
        )
        num_days = st.slider("Number of days to plan", min_value=1, max_value=7, value=7)
        submitted = st.form_submit_button("Generate Content Calendar", type="primary")

    if submitted:
        topics = parse_topics_input(topics_raw)
        if not topics:
            st.error("Please enter at least one topic before generating.")
        else:
            is_safe, hits = guardrails.check_topics(topics)
            if not is_safe:
                st.error(
                    "Guardrail blocked generation before calling the LLM. "
                    f"Banned word(s) detected in topic(s): {', '.join(hits)}"
                )
            else:
                selected_days = content_calendar.DEFAULT_DAYS[:num_days]
                with st.spinner(f"Generating {num_days}-day structured JSON calendar..."):
                    generated = content_calendar.generate_calendar(
                        topics=topics,
                        days=selected_days,
                        brand_voice=brand_voice,
                    )

                if not generated:
                    st.error(
                        "Failed to generate a valid calendar. Check your terminal/API key and try again."
                    )
                else:
                    remaining_flags = guardrails.scan_calendar_items(generated)
                    if remaining_flags:
                        summary = "; ".join(
                            f"{f['day']}: {', '.join(f['matches'])}" for f in remaining_flags
                        )
                        st.session_state.guardrail_notice = (
                            f"Guardrail flagged generated content ({summary}). Please edit or regenerate those row(s)."
                        )
                    else:
                        st.session_state.guardrail_notice = ""

                    content_calendar.save_calendar(generated)
                    st.session_state.calendar = generated
                    st.session_state.editor_version += 1
                    st.success(f"Generated {len(generated)}-day calendar and saved to calendar.json!")

    if st.session_state.guardrail_notice:
        st.warning(st.session_state.guardrail_notice)

    if st.session_state.calendar:
        st.subheader("Edit Calendar")
        st.caption("Edit any cell below, save changes to calendar.json, or regenerate an individual day.")

        df = calendar_to_df(st.session_state.calendar)
        edited_df = st.data_editor(
            df,
            key=f"calendar_editor_{st.session_state.editor_version}",
            use_container_width=True,
            hide_index=True,
            column_config={
                "day": st.column_config.TextColumn("Day", disabled=True, width="small"),
                "type": st.column_config.TextColumn("Type", width="small"),
                "topic": st.column_config.TextColumn("Topic", width="medium"),
                "text": st.column_config.TextColumn("Post Text", width="large"),
                "hashtags": st.column_config.TextColumn("Hashtags (space/comma separated)", width="medium"),
            },
        )

        current_items = df_to_calendar_items(edited_df)
        post_edit_flags = guardrails.scan_calendar_items(current_items)
        if post_edit_flags:
            flagged_summary = "; ".join(
                f"{f['day']} ({', '.join(f['matches'])})" for f in post_edit_flags
            )
            st.warning(f"Guardrail warning in table text: {flagged_summary}")

        col_save, col_dl_json, col_dl_txt = st.columns(3)
        with col_save:
            if st.button("Save Table Edits to calendar.json", use_container_width=True):
                st.session_state.calendar = current_items
                content_calendar.save_calendar(current_items)
                st.success("Saved edits to calendar.json!")

        with col_dl_json:
            st.download_button(
                label="Download calendar.json",
                data=json.dumps(current_items, indent=2, ensure_ascii=False),
                file_name="calendar.json",
                mime="application/json",
                use_container_width=True,
            )

        with col_dl_txt:
            st.download_button(
                label="Download calendar.txt",
                data=calendar_to_text(current_items),
                file_name="calendar.txt",
                mime="text/plain",
                use_container_width=True,
            )

        st.divider()
        st.subheader("Regenerate Individual Days")
        regen_tweak = st.text_input(
            "Optional instruction for day regeneration",
            placeholder="e.g., make it shorter, funnier, or focus on beginners",
        )

        for idx, item in enumerate(current_items):
            row_col1, row_col2, row_col3 = st.columns([1.4, 5.6, 1.8])
            with row_col1:
                st.markdown(f"**{item['day']}**  \n`{item['type']}`")
            with row_col2:
                preview = item["text"] if len(item["text"]) <= 110 else item["text"][:107] + "..."
                st.write(f"**{item['topic']}** — {preview}")
            with row_col3:
                if st.button(f"Regenerate {item['day']}", key=f"regen_row_{idx}", use_container_width=True):
                    is_row_safe, row_hits = guardrails.check_topics([item["topic"], regen_tweak])
                    if not is_row_safe:
                        st.error(f"Blocked by guardrail: {', '.join(row_hits)}")
                    else:
                        with st.spinner(f"Regenerating {item['day']}..."):
                            updated = content_calendar.regenerate_day(
                                day=item["day"],
                                items=current_items,
                                tweak=regen_tweak,
                                brand_voice=brand_voice,
                            )
                        if updated:
                            new_flags = guardrails.scan_calendar_items([updated[idx]])
                            if new_flags:
                                st.session_state.guardrail_notice = (
                                    f"Guardrail flagged regenerated {item['day']}: "
                                    f"{', '.join(new_flags[0]['matches'])}"
                                )
                            else:
                                st.session_state.guardrail_notice = ""
                            st.session_state.calendar = updated
                            st.session_state.editor_version += 1
                            st.rerun()
                        else:
                            st.error(f"Failed to regenerate {item['day']}.")
    else:
        st.info("No calendar loaded yet. Enter your topics above and click **Generate Content Calendar**.")

with tab_voice_compare:
    st.subheader("Stretch Goal: Brand Voice Before / After Comparison")
    st.caption("Compare generated posts on the exact same topic without vs. with a brand voice.")

    compare_topic = st.text_input(
        "Comparison topic",
        value="Shipping my Week 4 AI project",
    )
    compare_voice = st.text_input(
        "Brand voice to test",
        value=brand_voice or "Dry humor, concise developer mentor, zero corporate buzzwords",
    )

    if st.button("Compare Before vs. After", type="primary"):
        is_safe, hits = guardrails.check_topics([compare_topic, compare_voice])
        if not is_safe:
            st.error(f"Guardrail blocked comparison: {', '.join(hits)}")
        else:
            with st.spinner("Generating both versions..."):
                without_voice = content_calendar.generate_calendar(
                    topics=[compare_topic],
                    days=["Monday"],
                    brand_voice="",
                )
                with_voice = content_calendar.generate_calendar(
                    topics=[compare_topic],
                    days=["Monday"],
                    brand_voice=compare_voice,
                )

            col_before, col_after = st.columns(2)
            with col_before:
                st.markdown("### Before (No Brand Voice)")
                if without_voice:
                    st.info(without_voice[0]["text"])
                    st.write(" ".join(without_voice[0]["hashtags"]))
                else:
                    st.error("Generation failed.")

            with col_after:
                st.markdown("### After (With Brand Voice)")
                if with_voice:
                    st.success(with_voice[0]["text"])
                    st.write(" ".join(with_voice[0]["hashtags"]))
                else:
                    st.error("Generation failed.")