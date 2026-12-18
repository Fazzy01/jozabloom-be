def update_event(event, data):
    for key, value in data.items():
        setattr(event, key, value)
    event.save()
    return event


def delete_event(event):
    event.delete()
