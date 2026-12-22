import re

AREAS = {
    'Tamil Nadu': 'Tamil Nadu|Tamilnadu|Ariyalur|Chengalpattu|Chennai|Coimbatore|Cuddalore|Dharmapuri|Dindigul|Erode|Kallakurichi|Kancheepuram|Kanchipuram|Karur|Krishnagiri|Madurai|Mayiladuthurai|Nagapattinam|Namakkal|Nilgiris|Perambalur|Pudukkottai|Ramanathapuram|Ranipet|Salem|Sivaganga|Tenkasi|Thanjavur|Theni|Thoothukudi|Tiruchirappalli|Trichy|Tirunelveli|Tirupathur|Tiruppur|Tiruvallur|Tiruvannamalai|Tiruvarur|Vellore|Viluppuram|Virudhunagar|Hosur|Tirupur|Tuticorin|Ooty',
    'Kerala': 'Kerala|Alappuzha|Alleppey|Ernakulam|Idukki|Kannur|Kasaragod|Kollam|Kottayam|Kozhikode|Calicut|Malappuram|Palakkad|Pathanamthitta|Thiruvananthapuram|Trivandrum|Thrissur|Wayanad|Kochi|Cochin',
    'Karnataka': 'Karnataka|Bengaluru|Bangalore|Mysore|Mysuru|Mangalore|Mangaluru|Hubli|Hubballi|Udupi',
    'Telangana': 'Telangana|Hyderabad|Secunderabad|Warangal',
    'Hyderabad': 'Hyderabad|Secunderabad',
    'Bengaluru': 'Bengaluru|Bangalore',
    'Kochi': 'Kochi|Cochin',
    'Thiruvananthapuram': 'Thiruvananthapuram|Trivandrum',
}

def names(place):
    place=place.strip().casefold()
    for key, group in AREAS.items():
        if key.casefold()==place or (key in ('Bengaluru','Kochi','Thiruvananthapuram') and place in group.lower().split('|')) or (place=='tamilnadu' and key=='Tamil Nadu'):
            return group.split('|')
    return [place]

def choices(raw, listings):
    wanted=[x.strip() for x in re.split('[,;\\n]', raw) if x.strip()]
    available=sorted(set(listings))
    result=[]
    seen=set()
    for label in wanted+available:
        if label.casefold() in seen:continue
        seen.add(label.casefold())
        aliases={x.casefold() for x in names(label)}
        result.append(dict(label=label,preferred=label in wanted,places=[v for v in available if v.casefold() in aliases]))
    return result
