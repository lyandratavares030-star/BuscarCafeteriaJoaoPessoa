import csv
import time
import os
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Mapeamento de logradouros comuns aos bairros de João Pessoa para maior precisão
MAPA_RUAS_BAIRROS = {
    "hilda coutinho lucena": "Manaíra",
    "joão rodrigues alves": "Bancários",
    "des. aurélio m. de albuquerque": "Bancários",
    "esperança": "Manaíra",
    "emílio de araújo chaves": "Miramar",
    "joaquim gonçalves de assis": "Bessa",
    "manoel arruda cavalcante": "Manaíra",
    "argemiro de figueiredo": "Bessa",
    "souza lemos": "Manaíra",
    "nego": "Tambaú",
    "hilton souto maior": "Mangabeira",
    "targino teixeira": "Altiplano",
    "mírian barreto rabelo": "Manaíra",
    "cabo branco": "Cabo Branco",
    "desportista aurélio rocha": "Tambaú",
    "josé firmino ferreira": "Bancários",
    "antônio lira": "Tambaú",
    "edson ramalho": "Manaíra",
    "joaquim borba filho": "Bancários",
    "joão maurício": "Tambaú",
    "flávio ribeiro coutinho": "Manaíra",
    "oliveira curchatuz": "Bessa",
    "evangelina francisca diniz": "Manaíra",
    "hevangelina francisca diniz": "Manaíra",
    "euzely fabrício de souza": "Manaíra",
    "joão cirilo da silva": "Altiplano",
    "carteiro olivio pontes": "Bancários",
    "waldemar de mesquita accioly": "Bancários",
    "carlos da silva brandão": "Bancários",
    "alm. tamandaré": "Tambaú",
    "josé américo de almeida": "Torre",
    "joão machado": "Centro",
    "orlando di cavalcanti villar": "Altiplano",
    "conselheiro henrique": "Centro",
    "cesarino da nóbrega": "Bancários",
    "odon bezerra": "Tambiá",
    "praia do bessa": "Bessa",
    "epitácio pessoa": "Bairro dos Estados",
    "moriah shopping": "Tambauzinho"
}

def extrair_bairro(address, name, search_bairro=None):
    if not address or address == "Endereço não disponível":
        return search_bairro or "Não informado"
        
    address_lower = address.lower()
    name_lower = name.lower()
    
    # Caso específico para DM Caffe
    if "dm caffe" in name_lower or "dm caffe" in address_lower:
        return "Bessa"
        
    # 1. Verificar se algum bairro conhecido está explicitamente escrito no endereço
    bairros_conhecidos = [
        "Tambaú", "Cabo Branco", "Manaíra", "Bessa", "Altiplano", 
        "Bancários", "Torre", "Centro", "Miramar", "Bairro dos Estados", 
        "Tambiá", "Mangabeira", "Valentina", "Geisel", "Tambauzinho", "Jaguaribe"
    ]
    for b in bairros_conhecidos:
        if b.lower() in address_lower:
            return b
            
    # 2. Verificar correspondência de rua/avenida
    for rua, bairro in MAPA_RUAS_BAIRROS.items():
        if rua in address_lower:
            return bairro
            
    # 3. Heurística baseada no nome
    for b in bairros_conhecidos:
        if b.lower() in name_lower:
            return b

    return search_bairro or "Outro"

# Categorias que indicam estabelecimentos tipicamente ligados a cafeteria/café
CATEGORIAS_CAFE = [
    "cafeteria", "café", "cafe", "espresso bar", "loja de café",
    "casa de chá", "coffee", "bistrô", "bistro"
]

# Categorias que claramente NÃO são cafeterias (só são aceitos se o nome contiver "café/cafeteria")
CATEGORIAS_EXCLUIDAS = [
    "posto de combustível", "sorvete", "bar e grill", "padaria", "loja de conveniência",
    "restaurante mineiro", "restaurante", "bar ", "supermercado", "farmácia",
    "posto ", "sorveteria", "hamburgueria", "pizzaria", "churrascaria"
]

def is_cafeteria(name, category):
    """
    Retorna True se o estabelecimento deve ser incluído como cafeteria.
    Critérios:
      1. Deve conter obrigatoriamente algum termo de café/cafeteria no nome ou na categoria.
      2. Não pode pertencer a categorias explicitamente excluídas (ex: posto de gasolina, farmácia, etc.).
    """
    name_lower = name.lower()
    category_lower = category.lower()
    
    # Termos estritos para identificação de café
    termos_cafe = ["café", "cafe", "cafeteria", "coffee", "espresso", "caffe", "caffè"]
    
    # Verifica se possui algum termo no nome ou na categoria
    possui_no_nome = any(t in name_lower for t in termos_cafe)
    possui_na_categoria = any(t in category_lower for t in termos_cafe)
    
    # Aceita bistrôs e casas de chá como categoria válida também
    outras_categorias_validas = ["bistrô", "bistro", "casa de chá", "casa de cha"]
    possui_outra_categoria = any(t in category_lower for t in outras_categorias_validas)
    
    if not (possui_no_nome or possui_na_categoria or possui_outra_categoria):
        return False
        
    # Categorias que não devem ser tratadas como cafeterias
    CATEGORIAS_EXCLUIDAS = [
        "posto de combustível", "posto de gasolina", "supermercado", "farmácia",
        "hamburgueria", "pizzaria", "churrascaria", "sorveteria", "sorvete",
        "loja de conveniência", "bar e grill", "bar de", "distribuidora", "mercado"
    ]
    
    if any(ex in category_lower for ex in CATEGORIAS_EXCLUIDAS):
        return False
        
    return True

def main():
    print("=" * 60)
    print("      BUSCA AUTOMATIZADA DE CAFETERIAS EM JOÃO PESSOA - PB")
    print("=" * 60)
    
    # 1. Configurar opções do Chrome
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--log-level=3")  # Minimiza logs do console
    # Evita mensagens de "Chrome está sendo controlado por software de teste automatizado"
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    
    print("\nIniciando o Google Chrome...")
    try:
        driver = webdriver.Chrome(options=options)
    except Exception as e:
        print(f"\n[ERRO] Não foi possível iniciar o Google Chrome via Selenium: {e}")
        print("Certifique-se de que o Google Chrome está instalado no seu computador.")
        sys.exit(1)
        
    try:
        # 2. Configurar bairros para atualizar
        bairros_padrao = ["Tambaú", "Cabo Branco", "Manaíra", "Bessa", "Altiplano", "Bancários", "Torre", "Centro", "Miramar", "Bairro dos Estados", "Tambiá", "Mangabeira"]
        bairro_especifico = None
        
        if len(sys.argv) > 1:
            # Reconstrói o bairro se ele vier com espaços separados como argumentos múltiplos
            bairro_especifico = " ".join(sys.argv[1:]).strip()
            print(f"Bairro especificado para atualização: {bairro_especifico}")
            bairros = [bairro_especifico]
        else:
            bairros = bairros_padrao
            
        # Dicionário para armazenar todas as cafeterias deduplicadas
        cafeterias_map = {}
        
        # Se um bairro específico for atualizado, mantemos os outros e limpamos apenas ele da base
        if bairro_especifico and os.path.exists(csv_path):
            try:
                with open(csv_path, mode='r', encoding='utf-8-sig') as file:
                    reader = csv.DictReader(file)
                    for row in reader:
                        # Remove apenas as cafeterias do bairro que será pesquisado para atualizá-lo
                        if row.get("Bairro") == bairro_especifico:
                            continue
                        key = row.get("Link Google Maps") if row.get("Link Google Maps") else f"{row.get('Nome')}::{row.get('Endereço')}"
                        cafeterias_map[key] = row
                print(f"Mantidos {len(cafeterias_map)} registros de outros bairros na base de dados.")
            except Exception as e:
                print(f"Aviso ao carregar base existente: {e}")
        
        for bairro in bairros:
            print("\n" + "=" * 60)
            print(f"  BUSCANDO CAFETERIAS NO BAIRRO: {bairro.upper()}")
            print("=" * 60)
            
            # Codifica o bairro para a busca do Google Maps
            bairro_encoded = bairro.replace(" ", "+")
            url = f"https://www.google.com/maps/search/cafeterias+em+{bairro_encoded},+Jo%C3%A3o+Pessoa,+PB"
            print(f"Navegando para: {url}")
            driver.get(url)
            
            # 3. Aguardar o carregamento da lista lateral (feed)
            print("Aguardando os resultados do bairro carregarem...")
            wait = WebDriverWait(driver, 15)
            
            feed_selectors = [
                (By.XPATH, "//div[@role='feed']"),
                (By.CSS_SELECTOR, "div[role='feed']"),
                (By.CSS_SELECTOR, "div.m67Ao")
            ]
            
            feed_element = None
            for by, sel in feed_selectors:
                try:
                    feed_element = wait.until(EC.presence_of_element_located((by, sel)))
                    if feed_element:
                        break
                except TimeoutException:
                    continue
                    
            if not feed_element:
                print(f"[AVISO] Não foi possível carregar a lista de resultados para o bairro {bairro}. Pulando...")
                continue
                
            # 4. Rolar a lista lateral para carregar todas as cafeterias (lazy loading)
            print("Rolando o painel de resultados do bairro para carregar todos os itens...")
            
            last_height = driver.execute_script("return arguments[0].scrollHeight", feed_element)
            no_change_count = 0
            max_no_change = 4
            
            while True:
                driver.execute_script("arguments[0].scrollTo(0, arguments[0].scrollHeight);", feed_element)
                time.sleep(2.5)  # Aguarda carregamento dos novos itens
                
                new_height = driver.execute_script("return arguments[0].scrollHeight", feed_element)
                
                if new_height == last_height:
                    no_change_count += 1
                    if no_change_count >= max_no_change:
                        # Tenta rolar um pouco para cima e para baixo de novo para garantir
                        driver.execute_script("arguments[0].scrollTo(0, arguments[0].scrollHeight - 300);", feed_element)
                        time.sleep(0.5)
                        driver.execute_script("arguments[0].scrollTo(0, arguments[0].scrollHeight);", feed_element)
                        time.sleep(2.0)
                        
                        new_height = driver.execute_script("return arguments[0].scrollHeight", feed_element)
                        if new_height == last_height:
                            print("Fim da lista para este bairro alcançado.")
                            break
                        else:
                            no_change_count = 0
                else:
                    no_change_count = 0
                    
                last_height = new_height
                
            # 5. Encontrar e extrair os cartões de cafeterias
            print("\nExtraindo informações das cafeterias deste bairro...")
            listings = driver.find_elements(By.CLASS_NAME, "Nv2PK")
            
            if not listings:
                print("[Info] Utilizando estratégia de seletor alternativa...")
                links = driver.find_elements(By.CSS_SELECTOR, "a.hfpxzc")
                listings = []
                for link in links:
                    try:
                        parent = link.find_element(By.XPATH, "./ancestor::div[contains(@class, 'Nv2PK') or @role='article' or contains(@class, 'bfba7c')]")
                        listings.append(parent)
                    except NoSuchElementException:
                        listings.append(link)
                        
            print(f"Total de estabelecimentos encontrados neste bairro: {len(listings)}")
            
            for idx, listing in enumerate(listings, 1):
                try:
                    name = ""
                    try:
                        link_el = listing.find_element(By.CSS_SELECTOR, "a.hfpxzc")
                        name = link_el.get_attribute("aria-label")
                        maps_url = link_el.get_attribute("href")
                    except NoSuchElementException:
                        maps_url = ""
                        
                    if not name:
                        try:
                            title_el = listing.find_element(By.CLASS_NAME, "qBF1Pd")
                            name = title_el.text
                        except NoSuchElementException:
                            name = "Cafeteria Sem Nome"
                    
                    card_text = listing.text
                    lines = card_text.split('\n')
                    
                    address = "Endereço não disponível"
                    rating = "N/A"
                    category = "Cafeteria"
                    
                    for line in lines[1:]:
                        line_lower = line.lower().strip()
                        
                        if any(kw in line_lower for kw in ["aberto", "fechado", "fecha às", "abre às", "fechará", "consumo no local", "retirada na porta", "entrega", "pedidos"]):
                             continue
                             
                        if ("(" in line and ")" in line) or "· cafeteria" in line_lower or "· café" in line_lower or "· casa de chá" in line_lower:
                            parts = line.split("·")
                            if len(parts) > 0:
                                rating = parts[0].strip()
                            if len(parts) > 1:
                                category = parts[1].strip()
                            continue
                            
                        if address == "Endereço não disponível" and len(line) > 3:
                            address = line
                            
                    if address != "Endereço não disponível" and "joão pessoa" not in address.lower():
                        address = f"{address}, João Pessoa - PB"
                    
                    # Resolve o bairro usando a heurística inteligente
                    bairro_resolvido = extrair_bairro(address, name, bairro)
                    
                    # Validação: verificar se é realmente uma cafeteria/café
                    if not is_cafeteria(name, category):
                        print(f"    [IGNORADO] '{name}' (Categoria: {category}) — não é uma cafeteria.")
                        continue
                    
                    # Deduplicação baseada no Link ou Nome+Endereço
                    key = maps_url if maps_url else f"{name}::{address}"
                    
                    if key not in cafeterias_map:
                        cafeterias_map[key] = {
                            "Nome": name,
                            "Bairro": bairro_resolvido,
                            "Endereço": address,
                            "Avaliação": rating,
                            "Categoria": category,
                            "Link Google Maps": maps_url
                        }
                        print(f"    [+] Adicionado: {name} ({bairro_resolvido})")
                    else:
                        # Se já estava no mapa com bairro "Outro" ou fallback genérico, mas agora encontramos bairro preciso, atualiza
                        if cafeterias_map[key]["Bairro"] in ["Outro", "Não informado"] and bairro_resolvido not in ["Outro", "Não informado"]:
                            cafeterias_map[key]["Bairro"] = bairro_resolvido
                            print(f"    [*] Atualizado Bairro de {name} -> {bairro_resolvido}")
                            
                except Exception:
                    continue
                    
        # 6. Salvar em arquivo CSV
        filename = "cafeterias_joao_pessoa.csv"
        csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
        
        print(f"\nSalvando um total de {len(cafeterias_map)} cafeteria(s) no arquivo CSV...")
        
        with open(csv_path, mode='w', encoding='utf-8-sig', newline='') as file:
            fieldnames = ["Nome", "Bairro", "Endereço", "Avaliação", "Categoria", "Link Google Maps"]
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            for row in cafeterias_map.values():
                writer.writerow(row)
                
        print(f"Sucesso! Dados salvos em: {csv_path}")
        print("\nProcesso finalizado com sucesso!")
        
    except Exception as e:
        print(f"\n[ERRO] Ocorreu uma falha durante a execução: {e}")
        
    finally:
        # Aguarda alguns segundos para o usuário ver e fecha o navegador
        time.sleep(5)
        print("Fechando o navegador...")
        driver.quit()

if __name__ == "__main__":
    main()
