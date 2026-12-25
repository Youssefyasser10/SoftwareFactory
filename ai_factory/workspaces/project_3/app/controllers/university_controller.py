from app.services.university_service import UniversityService
from typing import List

class UniversityController:
    def __init__(self):
        self.service = UniversityService()

    def create_university(self, name: str, location: str, year: int):
        return self.service.add_university(name, location, year)

    def list_universities(self):
        return self.service.get_all_universities()

    def remove_university(self, university_id: str):
        return self.service.delete_university(university_id)