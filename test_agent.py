import asyncio
import uuid

from src.agents.support_agent import run_agent, resume_agent


async def main():

    thread_id = str(uuid.uuid4())

    result = await run_agent(
        "Find Rahul's recent orders, check the refund policy, "
        "and prepare an email explaining the refund requirements.",
        thread_id
    )

    interrupts = result.get("__interrupt__", [])

    if not interrupts:
        print("No approval interrupt received.")
        print(result["messages"][-1].content)
        return

    draft = interrupts[0].value

    print("\nEMAIL FOR REVIEW")
    print("Draft ID:", draft["draft_id"])
    print("Recipient:", draft["recipient"])
    print("Subject:", draft["subject"])
    print("Body:", draft["body"])

    decision = input("\nApprove this email? (yes/no): ").strip().lower()

    approved = decision == "yes"

    result = await resume_agent(
        thread_id=thread_id,
        approved=approved,
        approver_id="local-test-user"
    )

    print("\nFINAL RESULT")

    print(result.get("approval_result"))


if __name__ == "__main__":
    asyncio.run(main())