from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.shortcuts import render,redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.conf import settings
import json
from pytube import YouTube
import os
import assemblyai as aai
import openai
from .models import BlogPost


# Create your views here.
@login_required
def index(request):
    return render (request, 'index.html') 


@csrf_exempt
def generate_blog(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            yt_link = data ['link']
            return JsonResponse({'content': yt_link})
        except(KeyError, json.JSONDecodeError):
            return JsonResponse({'error': 'Invalid data sent.'}, status=400)
   
    
        # get yt title 
        title = yt_title(yt_link)

        # get transcript 
        transcript = get_transcription(yt_link)
        if not transcript:
            return JsonResponse({'error': "Faild to get transcript"}, status=500)    

        # use OpenAI to generate blog 

        blog_content = generate_blog_from_transcription(transcription)
        if not blog_content:
            return JsonResponse({'error': "Faild to generate blog content"}, status=500)


        # save blog article to database

        new_blog_article = BlogPost.objects.create(
            user = request.user,
            youtube_title = title,
            youtube_link = yt_link,
            generated_content = blog_content
        )
        new_blog_article.save()    



        # return blog article as a responce 
        return JsonResponse({ 'content': blog_content})


    else:
        return JsonResponse({'error': 'Invalid request method.'}, status=405)



# def yt_link(link):
#     yt = YouTube(link)
#     title = yt.title
#     return title

def yt_title(link):
    yt = YouTube(link)
    title = yt.title
    return title

def downlode_audio(link):
    yt = YouTube(link)
    video = yt.streams.filter(only_audio=True).first()
    out_file = video.download(output_path=settings.MEDIA_ROOT)
    base,ext = os.path.splitext(out_file)
    new_file = base +'.mp3'
    os.rename(out_file, new_file)   
    return new_file

def get_transcription(link):
    audio_file = downlode_audio(link) 
    aai.settings.api_key = '0649add86a6a45a59a8bf64af3e07ed1' 

    transcriber = aai.Transcriber()
    transcrip = transcriber.transcribe(audio_file) 

    return transcrip.text




def generate_blog_from_transcription(transcription):
    # Use OpenAI API to generate blog content from the transcription
    # Implement the logic here
    openai_api_key = 'YOUR_OPENAI_API_KEY'
    # Your code to generate blog content using OpenAI API
    prompt = f"Generate a blog article based on the following transcription:\n\n{transcription}\n\nArticle:"
    
    response = openai.Completion.create(
        model = "text-davinci-003",
        prompt = prompt,
        max_tokens = 1000,
    )

    generate_content = response.choices[0].text.strip()
    return generate_content


def blog_list(request):
    blog_articles = BlogPost.objects.filter(user=request.user)
    return render(request, 'all-blogs.html', {'blog_articles': blog_articles})

def blog_details(request,pk):
    blog_article_details = BlogPost.objects.get(id=pk)
    if request.user == blog_article_details.user:
        return render(request, 'blog-details.html', {'blog_article_details': blog_article_details})
    else:
        return redirect('/')



def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('/')
        else:
            error_message = 'Invalid username or password.'
            return render(request, 'login.html', {'error_message': error_message})
    return render (request, 'login.html')


def user_signup(request):
    if request.method =='POST':
        username=request.POST['username']
        email=request.POST['email']
        password=request.POST['password']
        repeat_password = request.POST.get('repeatPassword')

        # repeat_password=request.POST.get['repeat_password']
        # You can add logic here to create a new user with the provided details
        # For now, we'll just render the signup page again

        if password == repeat_password:
            try:
                user = user.objects.create_user(username, email, password)
                user.save()
                login(request, user)
                return redirect('/')
            except:
                error_message = 'Error create account. Please try again.'
                return render(request, 'signup.html', {'error_message': 'Passwords do not match'})
        else:
            return render(request, 'signup.html', {'error_message': 'Passwords do not match'})
    return render (request, 'signup.html')

def user_logout(request):
    logout(request)
    return redirect('/')


