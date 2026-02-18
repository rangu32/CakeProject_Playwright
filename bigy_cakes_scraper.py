import json
import re
import csv


def extract_cakes_surgeon(html_file_path, output_csv_path):
    try:
        print(f"Reading {html_file_path}...")
        with open(html_file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 1. Locate the exact start of the searchResult JSON
        # We look for the key "searchResult" followed by a colon and an opening brace
        # We handle escaped quotes (\") which are common in this source
        start_marker = r'\\"searchResult\\":\{'
        match = re.search(start_marker, content)

        if not match:
            # Try alternative unescaped marker just in case
            start_marker = r'"searchResult":\{'
            match = re.search(start_marker, content)

        if not match:
            print("CRITICAL: Could not find 'searchResult' key in the HTML.")
            return

        # Move index to the start of the object (the first '{' after searchResult)
        start_index = match.end() - 1
        print(f"Found 'searchResult' starting at index {start_index}. Extracting object...")

        # 2. Bracket Counting to extract valid JSON
        # We walk through the string character by character to find the matching closing brace '}'
        # counting nesting levels.
        open_brackets = 0
        json_substring = ""

        for i in range(start_index, len(content)):
            char = content[i]
            json_substring += char

            if char == '{':
                open_brackets += 1
            elif char == '}':
                open_brackets -= 1

            # If we are back to 0, we found the end of the searchResult object
            if open_brackets == 0:
                break

        # 3. Clean the extracted string
        # The extraction is likely still full of escaped quotes (e.g. \"Title\")
        # We need to turn \" into " and \\ into \ to make it valid JSON
        clean_json = json_substring.replace('\\"', '"').replace('\\\\', '\\')

        # 4. Parse the Cleaned JSON
        try:
            data = json.loads(clean_json)
        except json.JSONDecodeError as e:
            print(f"JSON Parse Error on extracted block: {e}")
            # print("Snippet of failed JSON:", clean_json[:100])
            return

        # 5. Extract Products
        products = []
        try:
            # Path: Data -> Records -> [0] -> Results
            records = data.get('Data', {}).get('Records', [])
            if records:
                products = records[0].get('Results', [])
                print(f"SUCCESS: Found {len(products)} cakes.")
        except AttributeError:
            print("Structure mismatch in parsed JSON.")
            return

        if not products:
            print("No products found in the searchResult block.")
            return

        # 6. Write to CSV
        with open(output_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['Product Name', 'Brand', 'Price', 'Unit', 'Price Per Unit', 'Product ID', 'Image URL']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for p in products:
                # Safe extraction
                title = p.get('Title', {}).get('en', 'Unknown Product')
                brand = p.get('Brand', {}).get('Name', {}).get('en', 'Unknown Brand')

                # Image handling
                images = p.get('Images', [])
                img_url = "No Image"
                if images and isinstance(images, list) and len(images) > 0:
                    img_url = images[0].get('Large') or images[0].get('Thumbnail')

                writer.writerow({
                    'Product Name': title,
                    'Brand': brand,
                    'Price': p.get('DisplayPrice', 'N/A'),
                    'Unit': p.get('Unit', ''),
                    'Price Per Unit': p.get('PricePerUnitItem', ''),
                    'Product ID': p.get('ProductId', ''),
                    'Image URL': img_url
                })

        print(f"Done! Saved to '{output_csv_path}'")

    except Exception as e:
        print(f"An error occurred: {e}")


# --- Execution ---
if __name__ == "__main__":
    extract_cakes_surgeon('bigy_cakes.html', 'bigy_cakes_data.csv')