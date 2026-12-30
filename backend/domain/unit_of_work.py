from infrastructure.repositories import Repositories


class RentalUnitOfWork:
    def __init__(self, db, repositories=None):
        self.db = db
        self.repositories = repositories or Repositories(db)

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()

    def refresh(self, entity):
        self.db.refresh(entity)
