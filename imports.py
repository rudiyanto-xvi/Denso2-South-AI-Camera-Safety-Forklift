import os
import sys
path = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(path)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

""" IMPORTS GUI """
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

""" IMPORTS STANDARD """
import sys
import os
import subprocess
import json
from datetime import datetime
import pyodbc
from pyodbc import Error
import time
import requests
import socket
import threading
import logging
import cv2
from threading import Thread
import torch
from queue import Empty, Queue
import numpy as np
from urllib.parse import urlsplit, urlunsplit
from ultralytics import YOLO
import pygame
import math
import smtplib
from smtplib import SMTPAuthenticationError
from io import BytesIO
from email.message import EmailMessage