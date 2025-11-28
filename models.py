from pydantic import BaseModel

class Movietop(BaseModel):
    name: str
    id: int
    cost: int
    director: str
    is_oscar_winner: bool
    cover_image: str = None
    description_file: str = None