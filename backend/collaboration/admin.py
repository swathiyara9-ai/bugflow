from django.contrib import admin

from .models import Activity, Attachment, Comment

admin.site.register(Comment)
admin.site.register(Attachment)


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    readonly_fields = [f.name for f in Activity._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
