def update_contact_message(message, data):
    for key, value in data.items():
        setattr(message, key, value)
    message.save()
    return message


def delete_contact_message(message):
    message.delete()
