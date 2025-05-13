from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed

class BearerTokenAuthentication(TokenAuthentication):
    """
    Simple token based authentication using the 'Bearer' keyword in the header.
    
    Clients should authenticate by passing the token key in the "Authorization"
    HTTP header, prefixed by the string "Bearer ".  For example:
    
        Authorization: Bearer 401f7ac837da42b97f613d789819ff93537bee6a
    """
    keyword = 'Bearer'
    
    def authenticate_credentials(self, key):
        try:
            return super().authenticate_credentials(key)
        except AuthenticationFailed as e:
            # You can add any custom error handling or logging here
            raise e