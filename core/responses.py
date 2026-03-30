from rest_framework.response import Response


def api_response(data=None, message='', success=True, status=200):
    """
    Return a standardised API response.

    Success shape:
        {"success": true, "data": {...}, "message": "..."}

    Error shape:
        {"success": false, "errors": {...}, "message": "..."}
    """
    if success:
        payload = {
            'success': True,
            'data': data if data is not None else {},
            'message': message,
        }
    else:
        payload = {
            'success': False,
            'errors': data if data is not None else {},
            'message': message,
        }
    return Response(payload, status=status)
