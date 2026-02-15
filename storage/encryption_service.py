from cryptography.fernet import Fernet
import os


class EncryptionService:

    @staticmethod
    def generate_key():
        return Fernet.generate_key()

    @staticmethod
    def encrypt_file(input_path, output_path, key):
        fernet = Fernet(key)

        with open(input_path, 'rb') as file:
            original = file.read()

        encrypted = fernet.encrypt(original)

        with open(output_path, 'wb') as encrypted_file:
            encrypted_file.write(encrypted)

    @staticmethod
    def decrypt_file(input_path, output_path, key):
        fernet = Fernet(key)

        with open(input_path, 'rb') as enc_file:
            encrypted = enc_file.read()

        decrypted = fernet.decrypt(encrypted)

        with open(output_path, 'wb') as dec_file:
            dec_file.write(decrypted)
