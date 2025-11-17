"""Insert sample ModuleContent for modules 2 and 3.
Run: python scripts/seed_sample_contents.py
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from sqlmodel import Session
from app.db import engine
from app.models import ModuleContent

samples = [
    (2, "Networking Protocols Overview", 
     "TCP provides a reliable, connection-oriented service with congestion control and retransmission. "
     "UDP provides a connectionless, low-latency service without guarantees. The TCP three-way handshake (SYN, SYN-ACK, ACK) establishes a connection."),
    (2, "Sockets and Ports", 
     "Socket programming uses IP addresses and port numbers to identify endpoints. Ports below 1024 are well-known ports. A socket is identified by IP:port pairs for source and destination."),
    (3, "Unit Testing Basics", 
     "Unit testing verifies small units of code (functions or classes) in isolation. Test doubles (mocks, fakes, stubs) help replace dependencies during tests to assert behavior."),
    (3, "Test Coverage and Strategies", 
     "Good tests focus on behavior and edge cases. Code coverage measures which lines are executed by tests but high coverage doesn't guarantee correctness."),
]

with Session(engine) as session:
    for module_id, title, text in samples:
        mc = ModuleContent(module_id=module_id, title=title, content_text=text)
        session.add(mc)
    session.commit()
    print("Inserted sample contents for modules 2 and 3")
