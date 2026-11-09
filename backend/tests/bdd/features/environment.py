def after_scenario(context, scenario):
    client_manager = getattr(context, "client_manager", None)

    if client_manager is not None:
        client_manager.__exit__(None, None, None)
        context.client_manager = None
        context.client = None

    mongo_patcher = getattr(context, "mongo_patcher", None)
    if mongo_patcher is not None:
        mongo_patcher.stop()
        context.mongo_patcher = None
