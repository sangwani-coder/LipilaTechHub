from django import forms


class ContactMessageReplyForm(forms.Form):
    recipient = forms.EmailField(label="To")
    subject = forms.CharField(max_length=255)
    body = forms.CharField(
        label="Reply",
        widget=forms.Textarea(attrs={"rows": 8}),
    )
