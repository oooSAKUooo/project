import os
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer
from config import FTP_HOST, FTP_PORT, FTP_USER, FTP_PASS

def main():
    # Setup directory for the mock central DB
    central_dir = 'central_ftp_storage'
    if not os.path.exists(central_dir):
        os.makedirs(central_dir)

    print(f"Starting Mock FTP Server at ftp://{FTP_HOST}:{FTP_PORT}")
    print(f"Data directory: {os.path.abspath(central_dir)}")
    print(f"User: {FTP_USER} | Password: {FTP_PASS}")

    # Instantiate a dummy authorizer for managing 'virtual' users
    authorizer = DummyAuthorizer()

    # Define a new user having full r/w permissions
    authorizer.add_user(FTP_USER, FTP_PASS, central_dir, perm='elradfmwMT')

    # Instantiate FTP handler class
    handler = FTPHandler
    handler.authorizer = authorizer

    # Define a customized banner (string returned when client connects)
    handler.banner = "Mock Central DB FTP Server Ready."

    # Instantiate FTP server class and listen on chosen port
    address = (FTP_HOST, FTP_PORT)
    server = FTPServer(address, handler)

    # Set a limit for connections
    server.max_cons = 1000
    server.max_cons_per_ip = 500

    # Start FTP server with auto-restart loop (Robust Server Pattern)
    while True:
        try:
            print(">>> Starting/Restarting FTP listener...")
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopping Mock FTP Server gracefully by user (Ctrl+C).")
            break
        except Exception as e:
            print(f"\n[Error] FTP Server crashed: {e}")
            print("Restarting server in 2 seconds to keep connections alive...")
            import time
            time.sleep(2)

if __name__ == '__main__':
    main()
