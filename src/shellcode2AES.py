#!/usr/bin/env python3
"""
Shellcode Encryption Tool - Enterprise Grade
============================================

Encrypts raw shellcode with various encryption schemes for payload delivery.
Supports multiple output formats compatible with C, C#, PowerShell, and Python loaders.

OPSEC Considerations:
- Dynamic key generation to avoid static signatures
- Multiple encryption modes for evasion diversity
- Polymorphic output to prevent pattern matching

Author: Esteban Jiménez
License: MIT
"""

import sys
import os
import argparse
import secrets
import logging
import base64
import hashlib
from typing import Tuple, Optional
from pathlib import Path
from enum import Enum

try:
    from Crypto.Cipher import AES, ChaCha20
    from Crypto.Util.Padding import pad
    from Crypto.Random import get_random_bytes
except ImportError:
    print("[!] Error: pycryptodome not installed. Run: pip install pycryptodome", file=sys.stderr)
    sys.exit(1)


class EncryptionMode(Enum):
    """Supported encryption modes."""
    AES_CBC = "aes-cbc"
    AES_GCM = "aes-gcm"
    CHACHA20 = "chacha20"


class OutputFormat(Enum):
    """Supported output formats."""
    HEX = "hex"
    BASE64 = "base64"
    C_ARRAY = "c"
    CSHARP_ARRAY = "csharp"
    POWERSHELL = "powershell"
    PYTHON = "python"


# Configure logging
logging.basicConfig(
    format='[%(levelname)s] %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class ShellcodeEncryptor:
    """Handles encryption of raw shellcode with various algorithms."""

    def __init__(self, mode: EncryptionMode, key: Optional[bytes] = None, iv: Optional[bytes] = None):
        """
        Initialize the encryptor.

        Args:
            mode: Encryption mode to use
            key: Encryption key (auto-generated if None)
            iv: Initialization vector (auto-generated if None, not used for some modes)
        """
        self.mode = mode
        
        if mode == EncryptionMode.AES_CBC or mode == EncryptionMode.AES_GCM:
            self.key = key if key else get_random_bytes(32)  # AES-256
            self.iv = iv if iv else get_random_bytes(16)
        elif mode == EncryptionMode.CHACHA20:
            self.key = key if key else get_random_bytes(32)
            self.iv = iv if iv else get_random_bytes(12)  # ChaCha20 uses 96-bit nonce
        
        logger.debug(f"Initialized {mode.value} encryptor")

    def encrypt(self, data: bytes) -> bytes:
        """
        Encrypt shellcode data.

        Args:
            data: Raw shellcode bytes

        Returns:
            Encrypted shellcode bytes

        Raises:
            ValueError: If encryption fails
        """
        try:
            if self.mode == EncryptionMode.AES_CBC:
                cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
                encrypted_data = cipher.encrypt(pad(data, AES.block_size))
                return encrypted_data
            
            elif self.mode == EncryptionMode.AES_GCM:
                cipher = AES.new(self.key, AES.MODE_GCM, nonce=self.iv)
                encrypted_data, tag = cipher.encrypt_and_digest(data)
                # Prepend tag to encrypted data for decryption
                return tag + encrypted_data
            
            elif self.mode == EncryptionMode.CHACHA20:
                cipher = ChaCha20.new(key=self.key, nonce=self.iv)
                encrypted_data = cipher.encrypt(data)
                return encrypted_data
            
            else:
                raise ValueError(f"Unsupported encryption mode: {self.mode}")
        
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise ValueError(f"Encryption error: {e}")

    def get_key_hex(self) -> str:
        """Return encryption key as hex string."""
        return self.key.hex()

    def get_iv_hex(self) -> str:
        """Return IV/nonce as hex string."""
        return self.iv.hex()


class OutputFormatter:
    """Formats encrypted shellcode for various programming languages."""

    @staticmethod
    def format_output(data: bytes, fmt: OutputFormat, key: bytes, iv: bytes, mode: EncryptionMode) -> str:
        """
        Format encrypted data for specified output format.

        Args:
            data: Encrypted shellcode
            fmt: Desired output format
            key: Encryption key
            iv: IV/nonce
            mode: Encryption mode used

        Returns:
            Formatted string ready for copy-paste into loader
        """
        if fmt == OutputFormat.HEX:
            return OutputFormatter._format_hex(data, key, iv)
        elif fmt == OutputFormat.BASE64:
            return OutputFormatter._format_base64(data, key, iv)
        elif fmt == OutputFormat.C_ARRAY:
            return OutputFormatter._format_c_array(data, key, iv, mode)
        elif fmt == OutputFormat.CSHARP_ARRAY:
            return OutputFormatter._format_csharp_array(data, key, iv, mode)
        elif fmt == OutputFormat.POWERSHELL:
            return OutputFormatter._format_powershell(data, key, iv, mode)
        elif fmt == OutputFormat.PYTHON:
            return OutputFormatter._format_python(data, key, iv, mode)
        else:
            raise ValueError(f"Unsupported output format: {fmt}")

    @staticmethod
    def _format_hex(data: bytes, key: bytes, iv: bytes) -> str:
        """Format as hex string."""
        output = f"Key: {key.hex()}\n"
        output += f"IV:  {iv.hex()}\n"
        output += f"Encrypted: {data.hex()}"
        return output

    @staticmethod
    def _format_base64(data: bytes, key: bytes, iv: bytes) -> str:
        """Format as base64."""
        output = f"Key: {base64.b64encode(key).decode()}\n"
        output += f"IV:  {base64.b64encode(iv).decode()}\n"
        output += f"Encrypted: {base64.b64encode(data).decode()}"
        return output

    @staticmethod
    def _format_c_array(data: bytes, key: bytes, iv: bytes, mode: EncryptionMode) -> str:
        """Format as C byte arrays."""
        key_array = ', '.join([f"0x{b:02x}" for b in key])
        iv_array = ', '.join([f"0x{b:02x}" for b in iv])
        data_array = ', '.join([f"0x{b:02x}" for b in data])
        
        output = f"// Encryption: {mode.value.upper()}\n"
        output += f"unsigned char key[] = {{ {key_array} }};\n"
        output += f"unsigned char iv[] = {{ {iv_array} }};\n"
        output += f"unsigned char encrypted_shellcode[] = {{ {data_array} }};\n"
        output += f"unsigned int key_len = {len(key)};\n"
        output += f"unsigned int iv_len = {len(iv)};\n"
        output += f"unsigned int encrypted_len = {len(data)};\n"
        return output

    @staticmethod
    def _format_csharp_array(data: bytes, key: bytes, iv: bytes, mode: EncryptionMode) -> str:
        """Format as C# byte arrays."""
        key_array = ', '.join([f"0x{b:02x}" for b in key])
        iv_array = ', '.join([f"0x{b:02x}" for b in iv])
        data_array = ', '.join([f"0x{b:02x}" for b in data])
        
        output = f"// Encryption: {mode.value.upper()}\n"
        output += f"byte[] key = new byte[{len(key)}] {{ {key_array} }};\n"
        output += f"byte[] iv = new byte[{len(iv)}] {{ {iv_array} }};\n"
        output += f"byte[] encryptedShellcode = new byte[{len(data)}] {{ {data_array} }};\n"
        return output

    @staticmethod
    def _format_powershell(data: bytes, key: bytes, iv: bytes, mode: EncryptionMode) -> str:
        """Format as PowerShell byte arrays."""
        output = f"# Encryption: {mode.value.upper()}\n"
        output += f"$key = [byte[]] @({', '.join([f'0x{b:02x}' for b in key])})\n"
        output += f"$iv = [byte[]] @({', '.join([f'0x{b:02x}' for b in iv])})\n"
        output += f"$encrypted = [byte[]] @({', '.join([f'0x{b:02x}' for b in data])})\n"
        return output

    @staticmethod
    def _format_python(data: bytes, key: bytes, iv: bytes, mode: EncryptionMode) -> str:
        """Format as Python bytes."""
        output = f"# Encryption: {mode.value.upper()}\n"
        output += f"key = bytes.fromhex('{key.hex()}')\n"
        output += f"iv = bytes.fromhex('{iv.hex()}')\n"
        output += f"encrypted_shellcode = bytes.fromhex('{data.hex()}')\n"
        return output


def read_shellcode(file_path: Path) -> bytes:
    """
    Read raw shellcode from file.

    Args:
        file_path: Path to shellcode file

    Returns:
        Raw shellcode bytes

    Raises:
        FileNotFoundError: If file doesn't exist
        IOError: If file can't be read
    """
    try:
        with open(file_path, 'rb') as f:
            shellcode = f.read()
        
        if not shellcode:
            raise ValueError("Shellcode file is empty")
        
        logger.info(f"Read {len(shellcode)} bytes from {file_path}")
        return shellcode
    
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        raise
    except Exception as e:
        logger.error(f"Error reading file: {e}")
        raise IOError(f"Failed to read shellcode: {e}")


def derive_key_from_password(password: str, salt: Optional[bytes] = None) -> Tuple[bytes, bytes]:
    """
    Derive encryption key from password using PBKDF2.

    Args:
        password: User-provided password
        salt: Salt for key derivation (generated if None)

    Returns:
        Tuple of (key, salt)
    """
    if salt is None:
        salt = get_random_bytes(16)
    
    # Use PBKDF2 with 100000 iterations
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000, dklen=32)
    return key, salt


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Encrypt shellcode with AES or ChaCha20 for payload delivery',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Encrypt with auto-generated AES-256 key
  %(prog)s shellcode.bin -m aes-cbc -f csharp
  
  # Use password-derived key
  %(prog)s shellcode.bin -m aes-gcm -p MySecurePassword -f c
  
  # Use specific key and IV (hex)
  %(prog)s shellcode.bin -m chacha20 -k 0123456789ABCDEF... -i FEDCBA9876543210 -f python
  
  # Save output to file
  %(prog)s shellcode.bin -f powershell -o encrypted.ps1
        """
    )
    
    parser.add_argument('input', type=Path, help='Path to raw shellcode file')
    parser.add_argument('-m', '--mode', type=str, choices=[m.value for m in EncryptionMode],
                        default='aes-cbc', help='Encryption mode (default: aes-cbc)')
    parser.add_argument('-f', '--format', type=str, choices=[f.value for f in OutputFormat],
                        default='hex', help='Output format (default: hex)')
    parser.add_argument('-o', '--output', type=Path, help='Output file (default: stdout)')
    parser.add_argument('-k', '--key', type=str, help='Encryption key (hex string)')
    parser.add_argument('-i', '--iv', type=str, help='IV/nonce (hex string)')
    parser.add_argument('-p', '--password', type=str, help='Derive key from password')
    parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    # Set logging level
    if args.verbose:
        logger.setLevel(logging.DEBUG)
    
    try:
        # Read shellcode
        shellcode = read_shellcode(args.input)
        
        # Determine encryption mode
        mode = EncryptionMode(args.mode)
        
        # Determine key and IV
        key = None
        iv = None
        
        if args.password:
            logger.info("Deriving key from password...")
            key, salt = derive_key_from_password(args.password)
            logger.info(f"Salt (save this!): {salt.hex()}")
        elif args.key:
            try:
                key = bytes.fromhex(args.key)
                logger.debug(f"Using provided key ({len(key)} bytes)")
            except ValueError:
                logger.error("Invalid key format. Expected hex string.")
                sys.exit(1)
        
        if args.iv:
            try:
                iv = bytes.fromhex(args.iv)
                logger.debug(f"Using provided IV ({len(iv)} bytes)")
            except ValueError:
                logger.error("Invalid IV format. Expected hex string.")
                sys.exit(1)
        
        # Encrypt
        encryptor = ShellcodeEncryptor(mode, key=key, iv=iv)
        encrypted = encryptor.encrypt(shellcode)
        
        logger.info(f"Encrypted {len(shellcode)} bytes -> {len(encrypted)} bytes")
        
        # Format output
        output_format = OutputFormat(args.format)
        formatted = OutputFormatter.format_output(
            encrypted,
            output_format,
            encryptor.key,
            encryptor.iv,
            mode
        )
        
        # Write output
        if args.output:
            args.output.write_text(formatted)
            logger.info(f"Output written to {args.output}")
        else:
            print(formatted)
        
        logger.info("Encryption completed successfully")
        
    except FileNotFoundError as e:
        logger.error(str(e))
        sys.exit(1)
    except ValueError as e:
        logger.error(str(e))
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
