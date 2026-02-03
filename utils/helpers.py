def get_current_host(request):
    # when someone visits your site (like /login/), Django automatically creates a HttpRequest object — this object holds all the details of the user’s request.
    # protocol = 'https' if request.is_secure() else 'http'
    protocol = request.is_secure() and 'https' or 'http'

    host = request.get_host() 

    return "{protocol}://{host}".format(protocol=protocol, host=host)