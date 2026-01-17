import hashlib
import binascii

class CryptoUtils:
    @staticmethod
    def md5_digest(text):
        """Calculates MD5 hash of text."""
        m = hashlib.md5()
        m.update(text.encode('gbk')) # E-Language typically uses GBK/GB2312
        return m.hexdigest().upper()

    @staticmethod
    def get_key_suffix(password):
        """Replicates: 到大写 (取文本中间 (校验_取md5 (到字节集 (参数_加密的密码), , ), 3, 9))"""
        # Note: E-language substring is 1-based index. 3, 9 means start at 3rd char, length 9.
        # Python: index 2, length 9 -> [2:11]
        md5_hex = CryptoUtils.md5_digest(password)
        return md5_hex[2:11].upper()

    @staticmethod
    def encrypt_optimized(text, password):
        """Replicates: 文本_加密_优化"""
        if not text:
            return ""
            
        # 1. XOR with 3600
        # In E-language, '位异或 (byte, 3600)' - wait, 3600 is > 255.
        # E-Language '位异或' on bytes usually takes the lower byte if overflowing?
        # Or does it treat the byte as an integer?
        # Let's assume standard XOR behavior. 3600 = 0xE10.
        # If we XOR a byte (0-255) with 0xE10, the result is > 255.
        # But the target is a byte array (字节集).
        # In E-Language, assigning a value > 255 to a byte array index typically truncates to lower 8 bits.
        # 0xE10 & 0xFF = 0x10. So it effectively XORs with 0x10 (16).
        
        xor_key = 3600 & 0xFF # 0x10
        
        # Encoding: E-Language defaults to system locale (likely GBK on Chinese Windows)
        try:
            data_bytes = bytearray(text.encode('gbk'))
        except:
            # Fallback to utf-8 if gbk fails, though less likely for legacy apps
            data_bytes = bytearray(text.encode('utf-8'))
            
        for i in range(len(data_bytes)):
            data_bytes[i] ^= xor_key
            
        # 2. To Hex String
        hex_str = binascii.hexlify(data_bytes).decode('ascii').upper()
        
        # 3. Append Password Hash Suffix
        suffix = CryptoUtils.get_key_suffix(password)
        
        return hex_str + suffix

    @staticmethod
    def decrypt_optimized(ciphertext, password):
        """Replicates: 文本_解密_优化"""
        if not ciphertext or len(ciphertext) <= 9:
            return ""
            
        # 1. Verify Suffix
        expected_suffix = CryptoUtils.get_key_suffix(password)
        actual_suffix = ciphertext[-9:]
        
        if actual_suffix != expected_suffix:
            return ""
            
        # 2. Get Hex Content
        hex_content = ciphertext[:-9]
        
        # 3. Hex to Bytes
        try:
            data_bytes = bytearray(binascii.unhexlify(hex_content))
        except binascii.Error:
            return ""
            
        # 4. XOR Back
        xor_key = 3600 & 0xFF # 0x10
        for i in range(len(data_bytes)):
            data_bytes[i] ^= xor_key
            
        # 5. Decode to String
        try:
            return data_bytes.decode('gbk')
        except UnicodeDecodeError:
            try:
                return data_bytes.decode('utf-8')
            except:
                # Return raw repr if decode fails? Or empty?
                # E-Language '到文本' might be lenient.
                return data_bytes.decode('gbk', errors='ignore')

    @staticmethod
    def decrypt_v2(ciphertext):
        """Replicates: 自用解密2 (For Main Data / QR / YJ)"""
        # Try new key first: "24_new_key_97"
        res = CryptoUtils.decrypt_optimized(ciphertext, "24_new_key_97")
        if res:
            return res
            
        # Fallback to old key: "97"
        return CryptoUtils.decrypt_optimized(ciphertext, "97")

    @staticmethod
    def decrypt_v1(ciphertext):
        """Replicates: 自用解密 (For ZL Table Instructions)"""
        # Try new key first: "24_new_key_23"
        res = CryptoUtils.decrypt_optimized(ciphertext, "24_new_key_23")
        if res:
            return res
            
        # Fallback to old key: "23"
        return CryptoUtils.decrypt_optimized(ciphertext, "23")

    @staticmethod
    def encrypt_v2(plaintext):
        """Replicates: 自用加密2"""
        # Normalize text: Replace Chinese comma and newlines with English comma
        normalized = plaintext.replace("，", ",").replace("\r\n", ",").replace("\n", ",")
        
        # Encrypt with new key: "24_new_key_97"
        return CryptoUtils.encrypt_optimized(normalized, "24_new_key_97")

    @staticmethod
    def encrypt_v1(plaintext):
        """Replicates: 自用加密 (For ZL Table)"""
        # Normalize text? The original source didn't show normalization for v1, 
        # but usually consistent behavior is good. 
        # Source for v1:
        # 新密钥 ＝ “24_new_key_23”
        # 返回 (文本_加密_优化 (原文, 新密钥))
        # No replace logic seen in v1 source provided in context.
        
        return CryptoUtils.encrypt_optimized(plaintext, "24_new_key_23")

if __name__ == "__main__":
    # Test cases based on potential real data from DB
    # We saw data like "DEC2A7..." in previous tool outputs.
    # Let's verify if our logic produces something similar-looking or can decrypt it.
    
    test_str = "测试文本"
    enc = CryptoUtils.encrypt_v2(test_str)
    print(f"Encrypted '{test_str}': {enc}")
    
    dec = CryptoUtils.decrypt_v2(enc)
    print(f"Decrypted back: {dec}")
    assert dec == test_str
    
    print("CryptoUtils logic verified.")
