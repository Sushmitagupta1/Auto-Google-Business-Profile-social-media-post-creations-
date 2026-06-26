import asyncio
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import async_session_factory
from app.database.models import Outlet, DailySpecial
from app.services.post_service import generate_and_post, get_pending_specials_for_date

BATCH_SIZE = 5
DELAY_BETWEEN_POSTS = 30


async def daily_post_job():
    print(f"[Scheduler] Running daily post job at {datetime.utcnow().isoformat()}")
    today = date.today()

    async with async_session_factory() as db:
        pending = await get_pending_specials_for_date(db, today)

        if not pending:
            print(f"[Scheduler] No pending specials for {today}")
            return

        total = len(pending)
        print(f"[Scheduler] Found {total} specials to process (batches of {BATCH_SIZE}, {DELAY_BETWEEN_POSTS}s gap)")

        for i, special in enumerate(pending):
            try:
                print(f"  [{i+1}/{total}] Posting #{special.id}: {special.title} for outlet {special.outlet_id}")
                success = await generate_and_post(db, special.id)
                status = "✓" if success else "✗"
                print(f"  [{i+1}/{total}] {status} Result: {'success' if success else 'failed'}")

                if (i + 1) % BATCH_SIZE == 0 and (i + 1) < total:
                    print(f"  Batch complete, waiting {DELAY_BETWEEN_POSTS}s before next...")
                    await asyncio.sleep(DELAY_BETWEEN_POSTS)

            except Exception as e:
                print(f"  [{i+1}/{total}] ✗ Error posting special #{special.id}: {e}")

        print(f"[Scheduler] Job complete. Processed {total} specials.")


async def test_daily_job():
    print("[Scheduler] Running test job (manual trigger)")
    await daily_post_job()
