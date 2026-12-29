import asyncio
import selectors
from uuid import UUID

from app.db.session import AsyncSessionLocal, engine
from app.services.segment_service import (
    get_segment_contacts,
    count_segment_contacts,
)


ORGANIZATION_ID = UUID(
    "0e899e2e-999a-47b6-8585-534079b082f5"
)

APP_ID = UUID(
    "4b052b54-e823-4350-8bdf-2333c710f59b"
)

SEGMENT_ID = UUID(
    "e49adc72-a631-4977-8c6c-bf7513bdffd3"
)


async def main():
    try:
        async with AsyncSessionLocal() as session:

            contacts = await get_segment_contacts(
                session=session,
                organization_id=ORGANIZATION_ID,
                app_id=APP_ID,
                segment_id=SEGMENT_ID,
            )

            total = await count_segment_contacts(
                session=session,
                organization_id=ORGANIZATION_ID,
                app_id=APP_ID,
                segment_id=SEGMENT_ID,
            )

            print("\n--- SEGMENT EVALUATION RESULT ---")
            print(f"Total matching contacts: {total}")

            for contact in contacts:
                print(
                    f"Name: {contact.full_name} | "
                    f"Attributes: {contact.custom_attributes}"
                )

    except Exception as error:
        print("\nSegment evaluation failed!")
        print(f"Error: {error}")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(
        main(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        ),
    )


