
def understand_request(message):
    """
    Understand a farmer's agricultural service request
    in Kinyarwanda or English.
    """

    text = message.lower()

    result = {
        "service": None,
        "crop": None,
        "sector": None
    }

    # 1. Identify agricultural service

    if any(word in text for word in [
        "imbuto", "ifumbire", "seed", "fertilizer"
    ]):
        result["service"] = "Seeds and Fertilizers"

    elif any(word in text for word in [
        "kuhira", "irrigation"
    ]):
        result["service"] = "Irrigation Services"

    elif any(word in text for word in [
        "gutegura umurima",
        "untegurira umurima",
        "guhinga",
        "guhingisha",
        "land preparation",
        "ploughing"
    ]):
        result["service"] = "Land Preparation"

    elif any(word in text for word in [
        "udukoko",
        "indwara",
        "imiti",
        "pest",
        "disease"
    ]):
        result["service"] = "Pest and Disease Control"

    elif any(word in text for word in [
        "gusarura",
        "bansarurira",
        "isarura",
        "harvesting"
    ]):
        result["service"] = "Harvesting Services"

    elif any(word in text for word in [
        "kumisha",
        "kumishiriza",
        "nakumishiriza",
        "kubika umusaruro",
        "post-harvest",
        "processing"
    ]):
        result["service"] = "Post-Harvest Services"

    elif any(word in text for word in [
        "gutwara",
        "intwarira",
        "gutwarira",
        "imodoka",
        "transport",
        "kugeza ku isoko"
    ]):
        result["service"] = "Transportation and Market Services"

    # 2. Identify crop

    if any(word in text for word in [
        "ibirayi",
        "ikirayi",
        "potato",
        "irish potato"
    ]):
        result["crop"] = "Irish potato"

    elif any(word in text for word in [
        "ibigori",
        "igori",
        "maize",
        "corn"
    ]):
        result["crop"] = "Maize"

    elif any(word in text for word in [
        "ibishyimbo",
        "igishyimbo",
        "beans",
        "bean"
    ]):
        result["crop"] = "Beans"

    elif any(word in text for word in [
        "soya",
        "soybean",
        "soybeans"
    ]):
        result["crop"] = "Soybean"

    elif any(word in text for word in [
        "imyumbati",
        "umwumbati",
        "cassava"
    ]):
        result["crop"] = "Cassava"

    elif any(word in text for word in [
        "umuceri",
        "rice"
    ]):
        result["crop"] = "Rice"

    elif any(word in text for word in [
        "ingano",
        "wheat"
    ]):
        result["crop"] = "Wheat"

    # 3. Identify sector

    if "kabarore" in text:
        result["sector"] = "Kabarore"

    return result
