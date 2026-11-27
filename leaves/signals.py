"""Keep sick-note files on disk in step with the database rows."""

from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import LeaveRequest


def _delete_file_after_commit(storage, name):
    transaction.on_commit(lambda: storage.delete(name))


@receiver(pre_save, sender=LeaveRequest)
def remember_previous_attachment(sender, instance, **kwargs):
    instance._previous_attachment = None
    if instance.pk:
        instance._previous_attachment = (
            sender.objects.filter(pk=instance.pk).values_list("attachment", flat=True).first()
        )


@receiver(post_save, sender=LeaveRequest)
def delete_replaced_attachment(sender, instance, **kwargs):
    previous = getattr(instance, "_previous_attachment", None)
    if previous and previous != instance.attachment.name:
        _delete_file_after_commit(instance.attachment.storage, previous)


@receiver(post_delete, sender=LeaveRequest)
def delete_attachment_of_deleted_request(sender, instance, **kwargs):
    if instance.attachment:
        _delete_file_after_commit(instance.attachment.storage, instance.attachment.name)
