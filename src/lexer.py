def token_generator(file_path, chunk_size=560):
    buffer = ""
    with open(file_path, "r", encoding="utf-8") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            buffer += chunk
            # Keep last incomplete token in buffer
            if chunk[-1].isspace():
                buffer = ""
            else:
                yield buffer
                buffer = ""
        # yield any remaining token
        if buffer:
            yield buffer

def get_tokens(file_path: str) -> list:
    return list(token_generator(file_path, chunk_size=500))
         

         
