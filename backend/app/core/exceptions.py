"""Application-wide exception types."""
from fastapi import HTTPException, status


class AppException(Exception):
    """Base application exception."""
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(AppException):
    def __init__(self, resource: str, id: str):
        super().__init__(f"{resource} '{id}' not found", 404)


class UnauthorizedError(AppException):
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(message, 401)


class ForbiddenError(AppException):
    def __init__(self, message: str = "Forbidden"):
        super().__init__(message, 403)


class ValidationError(AppException):
    def __init__(self, message: str):
        super().__init__(message, 422)


class DatasetError(AppException):
    def __init__(self, message: str):
        super().__init__(message, 400)


class AgentError(AppException):
    def __init__(self, message: str):
        super().__init__(message, 500)


class ToolError(AppException):
    def __init__(self, tool_name: str, message: str):
        super().__init__(f"Tool '{tool_name}' error: {message}", 500)


class SQLSecurityError(AppException):
    def __init__(self, message: str):
        super().__init__(f"SQL Security violation: {message}", 400)


class DatabaseConnectionError(AppException):
    def __init__(self, message: str):
        super().__init__(f"Database connection error: {message}", 400)


def http_exception_handler(exc: AppException) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.message)
