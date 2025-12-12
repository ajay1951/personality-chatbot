# Use an official Python runtime as a parent image.
# Using a specific version is good practice. The "-slim" variant is smaller.
FROM python:3.10-slim

# Set the working directory inside the container
WORKDIR /app

# Copy the requirements file into the container
COPY requirements.txt .

# Install the Python dependencies specified in requirements.txt
# --no-cache-dir makes the image smaller
RUN pip install --no-cache-dir -r requirements.txt

# Copy all the application files from your project into the container
COPY . .

# Tell Docker that the container will listen on port 5000
EXPOSE 5000

# Define the command to run your application using Gunicorn
# Gunicorn will be found because it was installed in the step above.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]