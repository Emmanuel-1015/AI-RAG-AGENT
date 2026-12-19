"""Errors the API turns into HTTP responses."""


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


class ModelError(AppError):
    def __init__(self, message: str):
        super().__init__(message, status_code=503)


class NotFound(AppError):
    def __init__(self, message: str):
        super().__init__(message, status_code=404)
