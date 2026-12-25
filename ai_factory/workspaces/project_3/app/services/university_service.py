from app.models.university import University
from typing import List, Optional

class UniversityService:
    def __init__(self):
        self._universities: List[University] = []

    def add_university(self, name: str, location: str, year: int) -> University:
        university = University(name=name, location=location, established_year=year)
        self._universities.append(university)
        return university

    def get_all_universities(self) -> List[University]:
        return self._universities

    def get_university_by_id(self, university_id: str) -> Optional[University]:
        for uni in self._universities:
            if uni.id == university_id:
                return uni
        return None

    def delete_university(self, university_id: str) -> bool:
        for i, uni in enumerate(self._universities):
            if uni.id == university_id:
                self._universities.pop(i)
                return True
        return False