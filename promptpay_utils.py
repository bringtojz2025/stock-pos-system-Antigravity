import libscrc
import qrcode
from PIL import Image

def generate_promptpay_payload(id_value, amount=0.0):
    """
    Generate PromptPay payload string (EMVCo)
    id_value: Mobile number (08x...) or Tax ID (13 digits)
    amount: Amount to transfer (optional, 0 = not specified)
    """
    
    # Sanitize ID
    id_value = str(id_value).strip().replace('-', '').replace(' ', '')
    
    # Determine target type
    if len(id_value) == 10 and id_value.startswith('0'):
        # Mobile number: 0812345678 -> 66812345678
        target = '0066' + id_value[1:]
    elif len(id_value) == 13:
        # Tax ID / ID Card
        target = id_value
    else:
        # Try raw (e-Wallet or other) but usually warn
        target = id_value

    # 1. Payload Format Indicator (ID=00, Length=02, Value="01")
    payload = "000201"
    
    # 2. Point of Initiation Method (ID=01, Length=02, Value="11" for dynamic, "12" for static)
    # Use "12" (Static) if amount is 0, "11" (Dynamic) if amount > 0
    if amount > 0:
        payload += "010211" # Dynamic (QR reused not allowed technically, but loosely used)
    else:
        payload += "010212" # Static

    # 3. Merchant Account Information (ID=29, promptpay AID=A000000677010111)
    # Sub-ID 00 (AID)
    app_id = "A000000677010111"
    merchant_info = f"00{len(app_id):02}{app_id}"
    
    # Sub-ID 01 (Target type: 01=Mobile, 02=Tax ID, 03=e-Wallet)
    if len(target) >= 13 and target.isdigit(): # Tax ID
        # Note: Mobile formatted as 66xxxxxxxxx is 11 digits, treated as specific promptpay format
        if target.startswith('0066'): # It's mobile number formatted
             sub_rec = f"0113{target}"
        else: # Tax ID
             sub_rec = f"0213{target}"
    elif len(target) == 15 and target.isdigit(): # E-Wallet
        sub_rec = f"0315{target}"
    else:
         # Fallback logic for mobile calculated above
         sub_rec = f"0113{target}"

    merchant_info += sub_rec
    payload += f"29{len(merchant_info):02}{merchant_info}"

    # 4. Country Code (ID=58, Length=02, Value="TH")
    payload += "5802TH"

    # 5. Currency (ID=53, Length=03, Value="764" (THB))
    payload += "5303764"

    # 6. Transaction Amount (ID=54, Length=Var)
    if amount > 0:
        amt_str = f"{amount:.2f}"
        payload += f"54{len(amt_str):02}{amt_str}"

    # 7. Checksum (ID=63, Length=04)
    payload += "6304"
    
    # Calculate CRC16 (CCITT-FALSE)
    # We can use libscrc or manual calculation. Let's try manual if libscrc not available,
    # but requirements didn't check for libscrc. Let's stick to standard CRC16 text algo.
    # Actually, simpler to just implement CRC16 here to reduce dependencies.
    
    crc = crc16_ccitt(payload.encode('ascii'))
    payload += f"{crc:04X}"
    
    return payload

def crc16_ccitt(data):
    crc = 0xFFFF
    for byte in data:
        x = ((crc >> 8) ^ byte) & 0xFF
        x ^= x >> 4
        crc = ((crc << 8) ^ (x << 12) ^ (x << 5) ^ x) & 0xFFFF
    return crc

def generate_promptpay_qr(id_value, amount=0.0, save_path=None):
    """
    Generate QR Code image object (PIL Image)
    """
    payload = generate_promptpay_payload(id_value, amount)
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    if save_path:
        img.save(save_path)
        
    return img

if __name__ == "__main__":
    # Test
    pp_id = "0812345678"
    print(f"Payload for {pp_id}: {generate_promptpay_payload(pp_id, 100.50)}")
