def validate_lyrics_data(lyrics):
    if not isinstance(lyrics, list):
        return False
    
    for item in lyrics:
        if not isinstance(item, dict):
            return False
        if 'text' not in item or 'start' not in item or 'end' not in item:
            return False
        if not isinstance(item['start'], (int, float)) or not isinstance(item['end'], (int, float)):
            return False
        if item['start'] < 0 or item['end'] < 0:
            return False
        if item['end'] <= item['start']:
            return False
    
    # Check for chronological order
    for i in range(1, len(lyrics)):
        if lyrics[i]['start'] < lyrics[i-1]['end']:
            return False
    
    return True