import unittest

from india_adapter.scoring import CandidateEvidence, JobPosting, assess_job


class IndiaScoringTests(unittest.TestCase):
    def setUp(self):
        self.candidate = CandidateEvidence(
            skills=frozenset({"java", "spring boot", "sql", "rest api", "docker"}),
            preferred_locations=frozenset({"pune", "bengaluru", "hyderabad", "remote india"}),
            relevant_years=2.0,
        )

    def test_relevant_junior_java_role_scores_as_potential(self):
        job = JobPosting(
            title="Associate Java Backend Developer",
            company="Example",
            location="Pune",
            description="Build Java Spring Boot REST API services with SQL, Docker and unit testing.",
            required_years=2,
            source_url="https://example.com/jobs/123",
        )
        result = assess_job(self.candidate, job)
        self.assertGreaterEqual(result.score, 65)
        self.assertNotIn("POSSIBLY_MISCLASSIFIED_NON_SOFTWARE_ROLE", result.flags)

    def test_hr_role_mislabelled_as_software_is_flagged(self):
        job = JobPosting(
            title="Software Engineer Fresher",
            company="Example",
            location="Hyderabad",
            description="HR Generalist responsible for recruitment, payroll and employee relations.",
            source_url="https://example.com/jobs/456",
        )
        result = assess_job(self.candidate, job)
        self.assertIn("POSSIBLY_MISCLASSIFIED_NON_SOFTWARE_ROLE", result.flags)
        self.assertLessEqual(result.score, 20)

    def test_four_plus_years_is_flagged(self):
        job = JobPosting(
            title="Java Developer",
            company="Example",
            location="Bengaluru",
            description="Java Spring Boot backend engineer. Requires 5 years experience.",
            required_years=5,
            source_url="https://example.com/jobs/789",
        )
        result = assess_job(self.candidate, job)
        self.assertIn("EXPERIENCE_REQUIREMENT_4_PLUS", result.flags)


if __name__ == "__main__":
    unittest.main()
