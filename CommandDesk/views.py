from django.shortcuts import render

def index(request):
    return  render(request, "index.html")


def about(request):
    return render(request, "about.html")

def luso(request):
    return render(request, "luso.html")

def smartskool(request):
    return render(request, "smartskool.html")

def business(request):
    return render(request, "business.html")