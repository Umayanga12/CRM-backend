from rest_framework.views import exception_handler
from rest_framework import status
from rest_framework.exceptions import APIException


def custom_exception_handler(exc, context):
    """
    Custom DRF exception handler.

    All DRF exceptions are reformatted to:
        {"success": false, "errors": {...}, "message": "string"}
    """
    response = exception_handler(exc, context)

    if response is not None:
        errors = {}
        message = 'An error occurred.'

        data = response.data
        if isinstance(data, dict):
            # Separate non-field errors from field errors
            non_field = data.pop('non_field_errors', None)
            detail = data.pop('detail', None)

            if detail:
                message = str(detail)
            elif non_field:
                message = str(non_field[0]) if non_field else message

            errors = data
        elif isinstance(data, list):
            message = str(data[0]) if data else message

        response.data = {
            'success': False,
            'errors': errors,
            'message': message,
        }

    return response
