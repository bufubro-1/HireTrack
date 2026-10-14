def after_scenario(context, scenario):
    client_manager = getattr(context, "client_manager", None)

    if client_manager is not None:
        client_manager.__exit__(None, None, None)
        context.client_manager = None
        context.client = None