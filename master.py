# Alison Azman
# Dr. Yitzchak Novick
# MCOO 243 - Operating Systems - SEMESTER PROJECT
# master.py
# Due Dec 13 2026


import socket
import threading
import sys

OPTIMAL_TIME = 2
NON_OPTIMAL_TIME = 10

lock = threading.Lock()
slaves = {}
workload = {"A": 0, "B": 0}
jobs = {}


def time_for_job(slave_type, job_type):
   if slave_type==job_type:
       return OPTIMAL_TIME
   else:
       return NON_OPTIMAL_TIME


# assigning the job
def assign_job(job_id, job_type, client_socket):
    with lock:
        if "A" not in slaves and "B" not in slaves:
            print(f"No slaves connected to assign job {job_id}")
            return
        chosen=""
        if "A" not in slaves:
            chosen ="B"
        elif "B" not in slaves:
            chosen ="A"
        elif time_for_job("A", job_type) + workload["A"] < time_for_job("B", job_type) + workload["B"]:
            chosen = "A"
        else:
            chosen = "B"

        workload[chosen] += time_for_job(chosen, job_type)
        jobs[job_id] = chosen, time_for_job(chosen, job_type), client_socket
        message = f"{job_id}|{job_type}\n"
        slaves[chosen].sendall(message.encode())
        print(f"Sent job {job_id} to slave {chosen}")




# handling client's job
def handle_client_job(line, client_socket, client_address):
   parts = line.split("|")
   if len(parts) == 2 and parts[1].upper() in ("A", "B"):
       job_id = parts[0]
       job_type = parts[1].upper()
       print(f"Received job {job_id} (type {job_type}) from client {client_address}")
       assign_job(job_id, job_type, client_socket)
   else:
       print(f"Bad message from client {client_address}: \"{line}\"")



#client connection
def handle_client(client_socket, request_reader, client_address, first_line):
   print(f"Client connected from {client_address}")
   handle_client_job(first_line, client_socket, client_address)


   for line in request_reader:
       line = line.rstrip("\n")
       if line:
           handle_client_job(line, client_socket, client_address)
   print(f"Client {client_address} disconnected")




#slave connections
def handle_slave(slave_socket, request_reader, slave_type):
    with lock:
        slaves[slave_type]=slave_socket
    print(f"Slave {slave_type} is connected")

    for line in request_reader:
        line = line.rstrip("\n").split("|")
        if len(line) == 2 and line[1]=="COMPLETE":
            job_id = line[0]
            print(f"Slave {slave_type} has successfully completed job {job_id}")
            with lock:
                if job_id not in jobs:
                    print(f"Warning job id {job_id} is unknown")
                    continue
                chosen, time, client_socket = jobs[job_id]
                workload[chosen] -= time
                del jobs[job_id]
            try:
                message= f"{job_id}|COMPLETE\n"
                client_socket.sendall(message.encode())
                print(f"Notified client that the job {job_id} is now completed")
            except OSError as e:
                print(f"Could not tell client about job {job_id}, ended:{e}")
    print(f"Slave {slave_type} disconnected")
    with lock:
        del slaves[slave_type]
        workload[slave_type]=0


def handle_connection(conn_socket, address):
   try:
       with conn_socket, conn_socket.makefile("r") as request_reader:
           first_line = request_reader.readline().rstrip("\n")


           # Slave starts with A or B
           # Client job will start with ("id|type").
           if first_line.upper() in ("A", "B"):
               handle_slave(conn_socket, request_reader, first_line.upper())
           elif "|" in first_line:
               handle_client(conn_socket, request_reader, address, first_line)
           else:
               print(f"Unknown connection from {address}: \"{first_line}\"")
   except OSError as e:
       print(f"Connection with {address} ended: {e}")



def main():
    if len(sys.argv) != 2:
        print("Usage: master.py <port number>", file=sys.stderr)
        sys.exit(1)

    port_number = int(sys.argv[1])

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as master_socket:
            master_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            master_socket.bind(("", port_number))
            master_socket.listen()
            print(f"Master listening on port {port_number}")

            while True:
                conn_socket, address = master_socket.accept()
                threading.Thread(target=handle_connection, args=(conn_socket, address),
                                 daemon=True).start()

    except OSError as e:
        print(f"Exception caught when trying to listen on port {port_number} "
              f"or listening for a connection")
        print(e)


if __name__ == "__main__":
    main()
