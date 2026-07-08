"""
Seeds the database with representative sample data for local development
and demoing the LookupHCPHistory / GenerateSalesInsights tools.

Run with: python -m app.seed
"""
import logging
from datetime import date, timedelta

from app.database import SessionLocal
from app.models.followup import FollowUp, FollowUpStatus
from app.models.hcp import HCP
from app.models.interaction import Interaction, InteractionType, Sentiment

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def seed() -> None:
    db = SessionLocal()
    try:
        if db.query(HCP).count() > 0:
            logger.info("Database already contains HCP data — skipping seed.")
            return

        today = date.today()

        dr_sharma = HCP(
            name="Dr. Anjali Sharma",
            specialty="Cardiology",
            hospital="City General Hospital",
            city="Mumbai",
        )
        dr_lee = HCP(
            name="Dr. Michael Lee",
            specialty="Endocrinology",
            hospital="Riverside Medical Center",
            city="San Francisco",
        )
        dr_patel = HCP(
            name="Dr. Raj Patel",
            specialty="Oncology",
            hospital="Metro Cancer Institute",
            city="Chicago",
        )
        db.add_all([dr_sharma, dr_lee, dr_patel])
        db.flush()

        interactions = [
            Interaction(
                hcp_id=dr_sharma.id,
                interaction_type=InteractionType.IN_PERSON,
                meeting_date=today - timedelta(days=45),
                duration_minutes=30,
                products=["Cardiozen", "Cardiozen XR"],
                samples_shared=["Cardiozen x10"],
                brochures_shared=["Cardiozen Clinical Data Brochure"],
                sentiment=Sentiment.POSITIVE,
                summary="Discussed Cardiozen XR efficacy data; Dr. Sharma expressed strong interest in switching high-risk patients.",
                notes="Very receptive. Asked for peer-reviewed studies on long-term outcomes.",
                followup_date=today - timedelta(days=15),
                source="manual",
            ),
            Interaction(
                hcp_id=dr_sharma.id,
                interaction_type=InteractionType.PHONE_CALL,
                meeting_date=today - timedelta(days=15),
                duration_minutes=15,
                products=["Cardiozen XR"],
                sentiment=Sentiment.NEUTRAL,
                competitor_mentioned="Vascunorm",
                summary="Follow-up call; Dr. Sharma mentioned she's also evaluating Vascunorm from a competitor for cost reasons.",
                notes="Price sensitivity is the main objection now.",
                followup_date=today + timedelta(days=20),
                source="manual",
            ),
            Interaction(
                hcp_id=dr_lee.id,
                interaction_type=InteractionType.IN_PERSON,
                meeting_date=today - timedelta(days=60),
                duration_minutes=25,
                products=["GlucoBalance"],
                samples_shared=["GlucoBalance x5"],
                brochures_shared=["GlucoBalance Dosing Guide"],
                sentiment=Sentiment.POSITIVE,
                summary="Introduced GlucoBalance for Type 2 diabetes management; Dr. Lee requested dosing guidance for elderly patients.",
                followup_date=today + timedelta(days=5),
                source="manual",
            ),
            Interaction(
                hcp_id=dr_patel.id,
                interaction_type=InteractionType.VIRTUAL,
                meeting_date=today - timedelta(days=10),
                duration_minutes=40,
                products=["OncoShield"],
                sentiment=Sentiment.NEGATIVE,
                competitor_mentioned="TumorGuard",
                summary="Virtual meeting; Dr. Patel raised concerns about OncoShield's side-effect profile compared to TumorGuard.",
                notes="Needs comparative safety data before considering a switch.",
                source="manual",
            ),
        ]
        db.add_all(interactions)
        db.flush()

        followup1 = FollowUp(
            interaction_id=interactions[1].id,
            date=today + timedelta(days=20),
            status=FollowUpStatus.PENDING,
            notes="Bring cost-comparison materials vs. Vascunorm.",
        )
        followup2 = FollowUp(
            interaction_id=interactions[2].id,
            date=today + timedelta(days=5),
            status=FollowUpStatus.PENDING,
            notes="Bring elderly-dosing guide for GlucoBalance.",
        )
        db.add_all([followup1, followup2])

        db.commit()
        logger.info("Seed data inserted: 3 HCPs, 4 interactions, 2 follow-ups.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
