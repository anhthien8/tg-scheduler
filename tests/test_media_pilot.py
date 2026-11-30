"""Media sellers on WEEX get the knowledge base's 30-day marketing-fee pilot instead of a
decline (owner, 2026-11-25); other exchanges keep the polite decline."""
import database as db
import dm_reply_tracker as tracker

A, U = 1, 404


async def _lead(agent_name: str, step: str = "prospect"):
    agent_id = await db.create_ai_agent({
        "name": agent_name, "provider": "gemini", "api_keys_json": ["k"],
        "system_prompt": "Sys", "knowledge_base": "KB",
    })
    await db.create_account({
        "id": A, "name": "BD", "phone": "+8400", "api_id": "x", "api_hash": "y", "session_name": "bd",
        "ai_agent_id": agent_id,
    })
    await db.set_account_ai_agent(A, agent_id)
    await db.get_or_create_followup_chat(account_id=A, user_id=U, username="media_kol", name="Media")
    await db.append_followup_chat_message(A, U, "user", "Text AMA $100 / X Space $200, here is my channel stats")
    if step != "prospect":
        await db.set_kol_step(A, U, step, actor="admin:test", reason="fixture")


async def test_weex_prospect_gets_the_pilot_not_the_decline():
    await _lead("WEEX Negotiator")
    text = await tracker.render_kol_step_prompt(A, U)
    assert tracker.MEDIA_PILOT_RULE in text and tracker.MEDIA_SELLER_RULE not in text
    rule = tracker.MEDIA_PILOT_RULE
    assert "30 days" in rule and "[DEAL_AGREED]" in rule and "MARKETING FEE & UPFRONT LADDER" in rule
    assert "[MEDIA]" not in rule  # the lead stays in the funnel, the AI stays on
    assert "$" not in rule        # every figure comes from the knowledge base, never from code


async def test_other_exchange_keeps_the_decline():
    await _lead("Bitbase Negotiator")
    text = await tracker.render_kol_step_prompt(A, U)
    assert tracker.MEDIA_SELLER_RULE in text and tracker.MEDIA_PILOT_RULE not in text


async def test_old_media_lead_on_weex_is_offered_the_pilot():
    await _lead("WEEX Negotiator", step="media")
    text = await tracker.render_kol_step_prompt(A, U)
    assert "GUIDANCE: " + tracker._MEDIA_PILOT_GUIDANCE in text and tracker.MEDIA_PILOT_RULE in text


async def test_old_media_lead_elsewhere_keeps_the_closed_guidance():
    await _lead("Bitbase Negotiator", step="media")
    text = await tracker.render_kol_step_prompt(A, U)
    assert tracker.MEDIA_PILOT_RULE not in text and "already got our polite decline" in text


async def test_media_seller_who_takes_the_pilot_moves_to_deal_agreed():
    await _lead("WEEX Negotiator", step="media")
    clean, res = await tracker.apply_kol_step_tags(A, U, "Here is the link 👇\n[DEAL_AGREED]")
    assert clean == "Here is the link 👇" and res["advanced"] == "deal_agreed"
    assert await db.get_kol_step(A, U) == "deal_agreed"


async def test_automation_still_cannot_jump_out_of_media_elsewhere():
    await _lead("WEEX Negotiator", step="media")
    res = await db.set_kol_step(A, U, "uid_received", actor="ai")
    assert res["changed"] is False and res["error"] == "terminal_requires_admin"
    await db.set_kol_step(A, U, "declined", actor="admin:test")
    res = await db.set_kol_step(A, U, "deal_agreed", actor="ai")
    assert res["changed"] is False and await db.get_kol_step(A, U) == "declined"
