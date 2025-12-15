import pickle
import joblib
import random
import numpy as np
import pandas as pd

from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import precision_score

from django.conf import settings
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.contrib.auth import update_session_auth_hash

from .models import DataFileUpload, OtpToken

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from django.core.mail import send_mail
from django.core.exceptions import ValidationError
from django.http import HttpResponseRedirect, JsonResponse


def index(request):
    return render(request, 'index.html')

def signup(request):
    if request.method == 'POST':
        # Handle form submission
        username = request.POST.get('username')
        email = request.POST.get('email')
        pass1 = request.POST.get('pass1')
        pass2 = request.POST.get('pass2')
    
        if pass1 != pass2:
            messages.error(request, "Passwords do not match")
            return redirect('signup')

        otp = ''.join([str(random.randint(0, 9)) for _ in range(6)])
        request.session['otp'] = otp

        # Save user
        user = User.objects.create_user(username=username, email=email, password=pass1)
        send_verification_email(user)
        messages.success(request, "An OTP was sent to your email")
        return redirect('verify',  username=request.POST['username'])
    
    return render(request, 'signup.html')

def send_verification_email(user):
    otp = OtpToken.objects.create(user=user)
    user.is_active = False
    user.save()

    subject = "Email Verification"
    message = f"""
        Hi {user.username}, here is your OTP {otp.otp_code} 
        Access the URL below to redirect back to the website
        http://127.0.0.1:8000/verify-email/{user.username}
    """
    sender = "yuvrajchandel510@gmail.com"
    receiver = [user.email]

    # send email
    send_mail(
        subject,
        message,
        sender,
        receiver,
        fail_silently=False,
    )

def otpVerify(request, username):
    if request.method == 'POST':
        otp_code = request.POST.get('otp_code')

        try:
            user = User.objects.get(username=username)
            user_otp = OtpToken.objects.filter(user=user).last()

            if user_otp and user_otp.otp_code == otp_code:
                user.is_active = True
                user.save()
                messages.success(request, "Acount creation succesful! You can login.")
                return redirect("login")
            else:
                messages.warning(request, "Invalid OTP entered. Please enter a valid OTP.")
                
        except User.DoesNotExist:
            messages.warning(request, "User not found.")

    return render(request, "otp.html")

def LoginPage(request):
    if request.method=='POST':
        username=request.POST.get('username')
        pass1=request.POST.get('pass')
        user=authenticate(request,username=username,password=pass1)
        if user is not None:
            login(request,user)
            messages.success(request, "Login successful.")
            return redirect('home')
        else:
           messages.error(request, 'Invalid username or password.')

    return render (request,'login.html')
    
def password_reset(request, uidb64=None, token=None):
    if uidb64 and token:
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None

        if user is not None and default_token_generator.check_token(user, token):
            if request.method == 'POST':
                new_password1 = request.POST['new_password1']
                new_password2 = request.POST['new_password2']
                if new_password1 == new_password2:
                    user.set_password(new_password1)
                    user.save()
                    update_session_auth_hash(request, user)  # Important to keep the user logged in
                    messages.success(request, 'Password has been changed')
                    return redirect('login')
                else:
                    messages.error(request, 'Passwords do not match.')
            return render(request, 'password_reset.html', {'uidb64': uidb64, 'token': token})
        else:
            messages.error(request, 'The reset link is invalid or has expired.')
            return redirect('password_reset')

    elif request.method == 'POST':
        email = request.POST['email']
        users = User.objects.filter(email=email)
        if users.exists():
            for user in users:
                token = default_token_generator.make_token(user)
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                reset_link = request.build_absolute_uri(f'/password_reset/{uid}/{token}/')
                send_mail(
                    'Password Reset Request',
                    f'Click the link to reset your password: {reset_link}',
                    settings.DEFAULT_FROM_EMAIL,
                    [email],
                    fail_silently=False,
                )
            messages.success(request, 'A password reset link has been sent to your email.')
            return redirect('login')
        else:
            messages.error(request, 'No user with that email found.')
    return render(request, 'password_reset.html')
    
def about(request):
    return render(request, 'about.html')

def contact(request):
    return render(request, 'contact.html')

@login_required
def home(request):
    return render(request, 'home.html')

def forgotPass(request):
    pass

def upload_data(request):
    if request.method == 'POST':
        data_file_name = request.POST.get('data_file_name')
        try:
            actual_file = request.FILES['actual_file_name']
            data = pd.read_csv(actual_file)
            
            # Assuming last column is the target variable and others are features
            X = data.iloc[:, :-1].values
            y = data.iloc[:, -1].values
            
            # Splitting the dataset into training and test sets
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=0)
            
            # Feature scaling
            sc = StandardScaler()
            X_train = sc.fit_transform(X_train)
            X_test = sc.transform(X_test)
            
            # Train the logistic regression model
            classifier = LogisticRegression(random_state=0)
            classifier.fit(X_train, y_train)
            
            # Serialize the model
            serialized_model = pickle.dumps(classifier)
            serialized_x_test = pickle.dumps(X_test)
            serialized_y_test = pickle.dumps(y_test)
            
            DataFileUpload.objects.create(
                file_name=data_file_name,
                actual_file=actual_file,
                trained_model_data=serialized_model,
                x_test_data=serialized_x_test,
                y_test_data=serialized_y_test
            )
            success = True
            message = "Dataset uploaded successfully."
            alert_class = "alert-success"
        
        except KeyError:
            messages.warning(request, "No file uploaded. Please upload a file.")
            success = False
            message = "Upload failed."
            alert_class = "alert-danger"
            
        except ValidationError as e:
            messages.warning(request, f"Validation error: {str(e)}")
            success = False
            message = "Validation error."
            alert_class = "alert-danger"
            
        except Exception as e:
            messages.warning(request, f"An error occurred: {str(e)}")
            success = False
            message = "An error occurred."
            alert_class = "alert-danger"
            
        return render(request, 'home.html', {'message': message, 'alert_class': alert_class})

def reports(request):
    all_data_files_objs=DataFileUpload.objects.all()
    return render(request,'reports.html',{'all_files':all_data_files_objs})

def view_data(request,id):
    obj = DataFileUpload.objects.get(id=id)
    df = pd.read_csv(obj.actual_file.path)
    columns = df.columns.tolist()
    return render(request,'view_data.html', {'id': id, 'columns': columns})

def retrieve_data_by_id(request, id):
    obj = DataFileUpload.objects.get(id=id)
    df = pd.read_csv(obj.actual_file.path)

    # Receive parameters from DataTables on the frontend
    draw = int(request.GET.get('draw', 1))
    start = int(request.GET.get('start', 0))
    length = int(request.GET.get('length', 10))
    
    # Paginate the data from the CSV using start and length
    paginated_df = df.iloc[start:start+length].reset_index()
    paginated_df['index'] = paginated_df['index'] + 1 + start

    # Convert the paginated data to a list of lists
    data = paginated_df.values.tolist()

    # Return a JSON response suitable for DataTables
    return JsonResponse({
        'draw': draw,
        'recordsTotal': len(df),
        'recordsFiltered': len(df),  # In case you add server-side filtering later on
        'data': data,
    })

def analysis(request,id):
    obj = DataFileUpload.objects.get(id=id)
    df = pd.read_csv(obj.actual_file.path)

    # Empty DataFrame Columns
    empty_columns = len(df.columns[df.isnull().all()].tolist())

    # Data Shape
    data_shape = df.shape

    # Unique Target Values
    # Assuming 'Class' is your target column
    unique_targets = df['Class'].unique().tolist()

    # Percentages
    percent_no_problem = 100 * (df[df['Class'] == 0].shape[0] / df.shape[0])
    percent_problem = 100 * (df[df['Class'] == 1].shape[0] / df.shape[0])

    # Null values check
    has_null = df.isnull().any().any()

    # Transactions
    fraud_transactions = df[df['Class'] == 1]
    normal_transactions = df[df['Class'] == 0]

    fraud_shape = fraud_transactions.shape
    normal_shape = normal_transactions.shape

    # Return or pass these to your template as context
    context = {
        'data_shape': data_shape,
        'unique_targets': unique_targets,
        'percent_no_problem': round(percent_no_problem, 3),
        'percent_problem': round(percent_problem, 3),
        'has_null': has_null,
        'fraud_shape': fraud_shape,
        'normal_shape': normal_shape
    }

    return render(request,'analysis.html', context)     

def prediction_button(request,id):
    return render(request,'fraud_detection.html', {'id': id})

def add_manual(request):
    return render(request,'add_manual.html')

def predict_data_manually(request):
    if request.method == 'POST':
        try:
            # Extract input data from the POST request
            def get_input_value(key):
                value = request.POST.get(key)
                if value is None:
                    raise ValueError(f"Missing value for {key}")
                return float(value)

            try:
                input_data = [
                    get_input_value('time'),
                    get_input_value('v1'), get_input_value('v2'), get_input_value('v3'), get_input_value('v4'),
                    get_input_value('v5'), get_input_value('v6'), get_input_value('v7'), get_input_value('v8'),
                    get_input_value('v9'), get_input_value('v10'), get_input_value('v11'), get_input_value('v12'),
                    get_input_value('v13'), get_input_value('v14'), get_input_value('v15'), get_input_value('v16'),
                    get_input_value('v17'), get_input_value('v18'), get_input_value('v19'), get_input_value('v20'),
                    get_input_value('v21'), get_input_value('v22'), get_input_value('v23'), get_input_value('v24'),
                    get_input_value('v25'), get_input_value('v26'), get_input_value('v27'), get_input_value('v28'),
                    get_input_value('amount')
                ]
            except ValueError as e:
                messages.error(request, f"An error occurred: {str(e)}")
                return redirect('add_manual')

            model_path = 'savedModel/model.joblib'
            loaded_model = joblib.load(model_path)

            # Convert input data to the required format (e.g., numpy array)
            input_data_array = np.array([input_data])

            # Perform prediction
            prediction = loaded_model.predict(input_data_array)

            # Determine if the transaction is fraudulent or not
            if prediction[0] == 1:
                prediction_result = "Fraudulent Transaction"
            else:
                prediction_result = "Non-Fraudulent Transaction"

            # Render the result to the user
            context = {
                'prediction_result': prediction_result
            }
            return render(request, 'predict_manual.html', context)

        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")
            return redirect('add_manual')

    return render(request, 'add_manual.html')

def add_csv(request, id):
    return render(request,'add_csv.html', {'id': id})

def predict_csv_multi(request, id):
    
    if request.method == 'POST':
        try:
            obj = DataFileUpload.objects.get(id=id)

            # Deserialize the stored model
            model_binary = obj.trained_model_data
            loaded_model = pickle.loads(model_binary)

            # Deserialize X_test and y_test
            X_test = pickle.loads(obj.x_test_data)
            y_test = pickle.loads(obj.y_test_data)

            # Predict on X_test
            y_pred = loaded_model.predict(X_test)

            # Calculate precision
            precision = precision_score(y_test, y_pred)

            # Read the uploaded CSV file
            if 'actual_file_name' in request.FILES:
                dataFrame = pd.read_csv(request.FILES['actual_file_name'])

                # Check for required columns
                required_columns = ["Time", "V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10", 
                                    "V11", "V12", "V13", "V14", "V15", "V16", "V17", "V18", "V19", 
                                    "V20", "V21", "V22", "V23", "V24", "V25", "V26", "V27", "V28", "Amount"]

                if not all(col in dataFrame.columns for col in required_columns):
                    messages.warning(request, "CSV file is missing required columns.")
                    return redirect(f'/add_csv/{id}')

                # Predict using the model
                predictions = loaded_model.predict(dataFrame)

                statuses = ["Fraudulent Transaction" if pred == 1 else "Non-Fraudulent Transaction" for pred in predictions]

                combined_data = []
                for record, status in zip(dataFrame.to_dict(orient='records'), statuses):
                    combined_data.append({
                        'record': record,
                        'status': status
                    })

                context = {
                    'precision': f'{precision:.2%}',  # Precision as a percentage
                    'combined_data': combined_data,
                }

                return render(request, 'predict_csv.html', context)
            else:
                messages.warning(request, "No file uploaded. Please upload a CSV file.")
                return redirect(f'/add_csv/{id}')

        except Exception as e:
            messages.warning(request, f"An error occurred: {str(e)}")
            return redirect(f'/add_csv/{id}')
    else:
        return redirect(f'/add_csv/{id}')

def delete_data(request,id):
    obj=DataFileUpload.objects.get(id=id)
    obj.delete()
    messages.success(request, "File Deleted succesfully",extra_tags = 'alert alert-success alert-dismissible show')
    return HttpResponseRedirect('/reports')





# def predict_csv(request, id):
    if request.method == 'POST':
        try:
            obj = DataFileUpload.objects.get(id=id)

            # Deserialize the stored model
            model_binary = obj.trained_model_data
            loaded_model = pickle.loads(model_binary)

             # Deserialize X_test and y_test
            X_test = pickle.loads(obj.x_test_data)
            y_test = pickle.loads(obj.y_test_data)

            # Predict on X_test
            y_pred = loaded_model.predict(X_test)

            # Calculate precision
            precision = precision_score(y_test, y_pred)

            dataFrame = pd.read_csv(request.FILES['actual_file_name'])
            predictions = loaded_model.predict(dataFrame)

            statuses = ["Fraudulent Transaction" if pred == 1 else "Non-Fraudulent Transaction" for pred in predictions]

            combined_data = []
            for record, status in zip(dataFrame.to_dict(orient='records'), statuses):
                combined_data.append({
                    'record': record,
                    'status': status
                })
            context = {
                'precision': f'{precision:.2%}',    # Precision as a percentage
                'combined_data': combined_data,
            }
        
            return render(request,'predict_csv.html', context)
                
        except:
            messages.warning(request, "Invalid/wrong format. Please upload File.")
            return  redirect(f'/predict_csv/{id}')

def edit_profile(request):
    if request.method == 'POST':
        user = request.user
        user.username = request.POST['username']
        user.email = request.POST['email']
        user.first_name = request.POST['first_name']
        user.last_name = request.POST['last_name']
        
        user.save()
        messages.success(request, 'Account details updated successfully!')
        return redirect('edit_profile')  # Redirect to the same page to reflect changes
    
    context = {
        'user': request.user
    }
    return render(request, 'edit_profile.html', context)
        
def LogoutPage(request):
    logout(request)
    messages.success(request, "Logout successful.")
    return redirect('login')