import time
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException
from collections import defaultdict
import re

class MercadoLivreScraper:
    def __init__(self):
        chrome_options = Options()
        chrome_options.add_argument("--start-maximized")
        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 20)
        self.all_products = []
        
    def accept_cookies(self):
        try:
            cookie_button = self.wait.until(EC.element_to_be_clickable((By.XPATH, '//button[contains(text(), "Aceitar") or contains(text(), "Entendi")]')))
            cookie_button.click()
            time.sleep(2)
        except TimeoutException:
            pass
    
    def search_airfryer(self):
        print("🔍 Fazendo busca por airfryer...")
        self.driver.get("https://www.mercadolivre.com.br/")
        time.sleep(3)
        
        try:
            search_box = self.driver.find_element(By.XPATH, '//input[contains(@placeholder, "buscar") or contains(@class, "search")]')
            search_box.clear()
            search_box.send_keys("airfryer")
            search_box.submit()
            time.sleep(5)
        except:
            self.driver.get("https://lista.mercadolivre.com.br/airfryer")
            time.sleep(5)
        
        self.accept_cookies()
        time.sleep(3)
    
    def change_sort_filter(self, filter_name):
        try:
            print(f"🔄 Mudando para filtro: {filter_name}")
            
            sort_buttons = self.driver.find_elements(By.XPATH, '//button | //div[contains(text(), "Ordenar")] | //span[contains(text(), "Ordenar")]')
            
            for button in sort_buttons:
                try:
                    if button.is_displayed():
                        button.click()
                        time.sleep(2)
                        break
                except:
                    continue
            
            time.sleep(2)
            
            if filter_name == "Mais Relevantes":
                option_xpath = '//span[contains(text(), "relevante") or contains(text(), "Relevante")]'
            elif filter_name == "Melhor Avaliados":
                option_xpath = '//span[contains(text(), "avaliado") or contains(text(), "classificado") or contains(text(), "Avaliado")]'
            elif filter_name == "Menor Preço":
                option_xpath = '//span[contains(text(), "preço") or contains(text(), "Preço") or contains(text(), "menor")]'
            else:
                return False
            
            options = self.driver.find_elements(By.XPATH, option_xpath)
            for option in options:
                try:
                    if option.is_displayed():
                        option.click()
                        time.sleep(3)
                        return True
                except:
                    continue
            
            return False
            
        except Exception as e:
            print(f"⚠️ Erro ao mudar filtro: {e}")
            return False
    
    def navigate_to_page(self, page_number):
        if page_number == 1:
            return True
            
        try:
            print(f"📄 Navegando para página {page_number}")
            
            pagination_elements = self.driver.find_elements(By.XPATH, '//a | //button | //li')
            
            for element in pagination_elements:
                try:
                    text = element.text.strip()
                    if text == str(page_number):
                        element.click()
                        time.sleep(4)
                        return True
                except:
                    continue
            
            return False
        except:
            return False
    
    def extract_products_robust(self):
        products = []
        time.sleep(3)
        
        print("🔍 Procurando produtos na página...")
        
        try:
            all_elements = self.driver.find_elements(By.XPATH, '//*')
            
            for element in all_elements:
                try:
                    text = element.text.strip()
                    if not text or len(text) < 50:
                        continue
                    
                    if "R$" in text and "air" in text.lower() and "fry" in text.lower():
                        price_match = re.search(r'R\$\s*([\d.,]+)', text)
                        if price_match:
                            price_text = price_match.group(1).replace('.', '').replace(',', '.')
                            
                            try:
                                price = float(price_text)
                            except:
                                continue
                            
                            if price < 150:
                                continue
                            
                            lines = text.split('\n')
                            title = lines[0] if lines else "Air Fryer"
                            
                            link = ""
                            try:
                                parent = element.find_element(By.XPATH, './ancestor::*[position() < 5]')
                                links = parent.find_elements(By.XPATH, './/a[@href]')
                                for link_elem in links:
                                    href = link_elem.get_attribute('href')
                                    if href and 'mercadolivre.com.br' in href and 'blog' not in href:
                                        link = href
                                        break
                            except:
                                continue
                            
                            if not link:
                                continue
                            
                            rating = "Não avaliado"
                            for line in lines:
                                if any(char.isdigit() for char in line) and ('⭐' in line or 'avalia' in line.lower()):
                                    rating = line
                                    break
                            
                            products.append({
                                'title': title,
                                'price': price,
                                'rating': rating,
                                'link': link
                            })
                            
                            print(f"✅ Encontrado: {title[:40]}... - R$ {price:.2f}")
                            
                except:
                    continue
                    
        except Exception as e:
            print(f"❌ Erro na extração: {e}")
            
        return products
    
    def scrape_with_filter(self, filter_name, pages=3):
        print(f"\n🎯 Coletando com filtro: {filter_name}")
        
        self.search_airfryer()
        
        if not self.change_sort_filter(filter_name):
            print(f"⚠️ Continuando sem filtro {filter_name}")
        
        filter_products = []
        
        for page in range(1, pages + 1):
            print(f"📖 Página {page}")
            
            if not self.navigate_to_page(page):
                if page > 1:
                    print(f"⏹️ Não há página {page}")
                    break
            
            page_products = self.extract_products_robust()
            filter_products.extend(page_products)
            print(f"📊 {len(page_products)} produtos encontrados")
            
            if len(page_products) == 0 and page > 1:
                break
        
        return filter_products
    
    def get_detailed_specifications(self, product_url):
        try:
            print(f"🔍 Acessando: {product_url[:60]}...")
            
            original_window = self.driver.current_window_handle
            self.driver.execute_script("window.open('');")
            self.driver.switch_to.window(self.driver.window_handles[1])
            self.driver.get(product_url)
            time.sleep(4)
            
            specifications = {}
            
            try:
                page_text = self.driver.find_element(By.TAG_NAME, 'body').text
                
                spec_keywords = ['capacidade', 'litros', 'voltagem', 'potência', 'watt', 'cor', 'material', 
                               'timer', 'temperatura', 'funções', 'peso', 'dimensões', 'garantia']
                
                lines = page_text.split('\n')
                for i, line in enumerate(lines):
                    line_lower = line.lower()
                    for keyword in spec_keywords:
                        if keyword in line_lower and len(line.strip()) < 50:
                            if i + 1 < len(lines):
                                value = lines[i + 1].strip()
                                if value and len(value) < 100:
                                    specifications[line.strip()] = value
                            
            except Exception as e:
                specifications = {"info": "Especificações extraídas do texto da página"}
            
            self.driver.close()
            self.driver.switch_to.window(original_window)
            return specifications
            
        except Exception as e:
            if len(self.driver.window_handles) > 1:
                self.driver.close()
            self.driver.switch_to.window(self.driver.window_handles[0])
            return {"erro": str(e)}
    
    def analyze_and_rank_products(self):
        if not self.all_products:
            return []
        
        product_counter = defaultdict(int)
        product_info = {}
        
        for product in self.all_products:
            normalized_title = product['title'].lower()
            normalized_title = re.sub(r'\d+[Ll]', ' ', normalized_title)
            normalized_title = re.sub(r'[^a-z0-9\s]', '', normalized_title)
            normalized_title = re.sub(r'\s+', ' ', normalized_title).strip()
            
            if len(normalized_title) > 5:
                product_counter[normalized_title] += 1
                
                if normalized_title not in product_info:
                    product_info[normalized_title] = product
        
        sorted_products = sorted(product_counter.items(), key=lambda x: x[1], reverse=True)
        
        ranked_products = []
        for product_name, frequency in sorted_products:
            product = product_info[product_name]
            ranked_products.append({
                'title': product['title'],
                'price': product['price'],
                'rating': product['rating'],
                'link': product['link'],
                'frequency': frequency
            })
        
        return ranked_products
    
    def run_complete_scraping(self):
        try:
            print("🚀 INICIANDO SCRAPING COMPLETO")
            print("=" * 50)
            
            filters = ["Mais Relevantes", "Melhor Avaliados", "Menor Preço"]
            
            for filter_name in filters:
                products = self.scrape_with_filter(filter_name, 2)
                self.all_products.extend(products)
                print(f"📦 Total acumulado: {len(self.all_products)} produtos")
                time.sleep(2)
            
            print(f"\n🎯 TOTAL GERAL: {len(self.all_products)} produtos")
            
            if not self.all_products:
                print("❌ Nenhum produto encontrado. Salvando resultado vazio.")
                self.save_to_file([], "melhores_airfryers.json")
                return
            
            print("\n📈 Analisando produtos...")
            ranked_products = self.analyze_and_rank_products()
            top_5 = ranked_products[:5]
            
            print(f"\n🔍 Coletando detalhes dos top 5...")
            for i, product in enumerate(top_5):
                print(f"📋 Produto {i+1}/5")
                specs = self.get_detailed_specifications(product['link'])
                product['specifications'] = specs
                time.sleep(2)
            
            self.save_to_file(top_5, "melhores_airfryers.json")
            
            print("\n" + "=" * 50)
            print("🏆 RESULTADOS FINAIS")
            print("=" * 50)
            
            for i, product in enumerate(top_5, 1):
                print(f"\n{i}. {product['title']}")
                print(f"   💰 Preço: R$ {product['price']:.2f}")
                print(f"   ⭐ Avaliação: {product['rating']}")
                print(f"   🔄 Frequência: {product['frequency']}x")
                print(f"   🔗 Link: {product['link'][:70]}...")
                
                if 'specifications' in product:
                    print("   📋 Especificações:")
                    for key, value in list(product['specifications'].items())[:3]:
                        print(f"      - {key}: {value}")
            
            print(f"\n💾 Arquivo salvo: melhores_airfryers.json")
            
        except Exception as e:
            print(f"❌ Erro: {e}")
        finally:
            self.driver.quit()
    
    def save_to_file(self, data, filename):
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"💾 Dados salvos em {filename}")

if __name__ == "__main__":
    scraper = MercadoLivreScraper()
    scraper.run_complete_scraping()