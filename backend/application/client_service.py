from infrastructure.repositories import Repositories


class ClientService:
    def __init__(self, repositories: Repositories):
        self.repositories = repositories

    def list_customers(self):
        return self.repositories.clients.list_customers()
