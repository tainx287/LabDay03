# Evaluation Report: Chatbot vs ReAct Agent

**Evaluation Model**: `gemini-2.5-flash`
**Date/Time**: 2026-06-01 11:11:52

## Detailed Test Cases Comparison

### TC_01: Simple Q&A
**Prompt**: *"What is the capital of Vietnam?"*

**Expected outcome hint**: `Hanoi`

#### 🤖 Baseline Chatbot Response
```text
The capital of Vietnam is **Hanoi**.
```
- **Latency**: 1674ms
- **Tokens**: 65

#### 🧠 ReAct Agent Response
```text
I am sorry, I cannot answer geographical questions. My capabilities are limited to checking stock, discounts, shipping, and tax calculations.
```
- **Latency**: 1764ms
- **Tokens**: 470
- **Steps**: 1

---

### TC_02: Stock Inquiry
**Prompt**: *"How many iPhones do we have in stock and what is the unit price?"*

**Expected outcome hint**: `10 units available. Price per unit: $999.00`

#### 🤖 Baseline Chatbot Response
```text
I apologize, but as an AI assistant, I don't have access to real-time inventory systems or current pricing information for any specific store or company. I cannot tell you how many iPhones are in stock or what their unit price is.

To get the most accurate and up-to-date information, you would need to:

*   **Check the website** of the retailer you're interested in (e.g., Apple Store, Best Buy, Verizon, etc.).
*   **Contact their customer service** directly.
*   **Visit the physical store** in person.
```
- **Latency**: 2346ms
- **Tokens**: 341

#### 🧠 ReAct Agent Response
```text
We have 10 iPhones in stock, and the unit price is $999.00.
```
- **Latency**: 2734ms
- **Tokens**: 926
- **Steps**: 2

---

### TC_03: Discount Application
**Prompt**: *"Is code 'WINNER' a valid discount coupon and how much off does it give?"*

**Expected outcome hint**: `10% off`

#### 🤖 Baseline Chatbot Response
```text
I cannot confirm whether 'WINNER' is a valid discount code or how much off it gives. Here's why:

*   **No Real-time Access:** As an AI, I don't have access to current, real-time databases of discount codes for various retailers.
*   **Merchant-Specific and Time-Limited:** Discount codes are almost always specific to a particular store or website, and they often have expiration dates or usage limits. A code like 'WINNER' could be active for one store today and inactive tomorrow, or never valid for another store.

**To find out if 'WINNER' is valid and what it offers, you would need to:**

1.  **Try it at Checkout:** The most straightforward way is to enter the code 'WINNER' during the checkout process on the specific website or app you are trying to use it on.
2.  **Check the Retailer's Website:** Look for promotional banners, a "deals" or "promotions" section, or their terms and conditions page.
3.  **Refer to the Source:** If you received the code from an email, advertisement, or specific promotion, check the details provided there.
```
- **Latency**: 4720ms
- **Tokens**: 815

#### 🧠 ReAct Agent Response
```text
Yes, 'WINNER' is a valid discount coupon and it gives 10.0% off.
```
- **Latency**: 3779ms
- **Tokens**: 1010
- **Steps**: 2

---

### TC_04: Shipping Cost
**Prompt**: *"How much does it cost to ship a 2.5kg package to Hanoi?"*

**Expected outcome hint**: `Shipping cost to Hanoi for 2.5kg is $10.00`

#### 🤖 Baseline Chatbot Response
```text
I cannot give you an exact price for shipping a 2.5kg package to Hanoi because I don't have access to real-time shipping calculators, nor do I know the origin country/city of the package, the desired shipping speed, or the specific carrier you'd choose.

The cost can vary significantly based on several factors:

1.  **Origin Country/City:** Shipping from the US will be vastly different from shipping from Australia, Germany, or a neighboring country like Thailand.
2.  **Shipping Carrier:** Major international carriers like FedEx, UPS, DHL, and your national postal service (e.g., USPS, Royal Mail, Canada Post, Australia Post) all have different pricing structures.
3.  **Service Type/Speed:**
    *   **Economy/Standard:** Slower (e.g., 7-30+ business days) but generally much cheaper.
    *   **Express/Priority:** Faster (e.g., 2-7 business days) but significantly more expensive.
4.  **Package Dimensions:** Even if you provide the weight, very bulky packages might be charged based on "volumetric weight" if it's greater than the actual weight.
5.  **Insurance and Tracking:** Adding these services will increase the cost.

**However, I can give you a very rough idea based on common international shipping scenarios from major Western countries (like the US, UK, Canada, Australia):**

*   **Economy/Standard Shipping (slowest, cheapest):** You might expect a range of **$50 - $120+ USD**.
*   **Express/Priority Shipping (fastest, most expensive):** This could easily range from **$100 - $250+ USD**, or even more, depending on the carrier and exact speed.

**To get an accurate quote, you would need to:**

1.  **Determine your exact origin country and city.**
2.  **Measure the exact dimensions** (length, width, height) of your package in addition to its weight.
3.  **Visit the websites of various carriers** (e.g., FedEx.com, UPS.com, DHL.com, USPS.com, RoyalMail.com, etc.) and use their online shipping calculators, entering all the details.
```
- **Latency**: 8481ms
- **Tokens**: 1479

#### 🧠 ReAct Agent Response
```text
The shipping cost for a 2.5kg package to Hanoi is $10.00.
```
- **Latency**: 3355ms
- **Tokens**: 1074
- **Steps**: 2

---

### TC_05: Multi-Step Shopping Calculation
**Prompt**: *"I want to buy 2 iPhones using discount coupon code 'WINNER' and ship them to Hanoi. The package weight is 2.5kg. What is the total cost including tax in Vietnam (VN)?"*

**Expected outcome hint**: `Calculation steps: 2 iPhones * 999 = 1998. Apply 10% discount = 1798.2. Add shipping of 10.0 = 1808.2. Add 10% tax in VN on 1808.2 = 180.82. Total = 1989.02`

#### 🤖 Baseline Chatbot Response
```text
I understand you're looking for the total cost of purchasing two iPhones and having them shipped to Hanoi, Vietnam. However, I cannot give you an exact total cost for several reasons:

1.  **iPhone Model and Price:** The cost of an iPhone varies significantly based on the model (e.g., iPhone 15 Pro Max vs. iPhone SE) and storage capacity. You haven't specified which model you intend to buy.
2.  **Discount Code 'WINNER':** I do not have access to real-time discount codes or specific retailer promotions.
    *   Is this code valid?
    *   Which retailer is it for?
    *   What exact discount does it provide (percentage, fixed amount, free shipping)?
    *   Does it apply to iPhones, and for how many?
3.  **Origin of Purchase:** The country you buy the iPhones from (e.g., USA, Singapore, etc.) will impact the base price, the currency, and potentially the shipping costs and import duties.
4.  **Shipping Carrier and Cost:** While you've provided the package weight (2.5kg), the shipping cost depends heavily on the specific international carrier you choose (e.g., DHL, FedEx, UPS, EMS) and the origin country.
5.  **Vietnam Import Taxes & Duties:** This is the most complex part and can fluctuate:
    *   **Import Duty:** Mobile phones are generally subject to import duties, though the specific rate can vary.
    *   **VAT (Value Added Tax):** Vietnam's standard VAT rate is 10%. This is usually calculated on the CIF value (Cost + Insurance + Freight) *plus* any import duties.
    *   **Customs Valuation:** Vietnamese customs will assess the value of the goods, and if they deem the declared value too low, they may adjust it, leading to higher taxes.
    *   **Customs Clearance Fees:** There might be additional fees charged by the shipping carrier or a local customs broker for processing the import.

**To get an accurate total cost, you would need to determine the following:**

1.  **Specific iPhone Model(s) and Storage:** Get the exact base price for two units.
2.  **Retailer & Apply Discount:** Verify the 'WINNER' coupon code with your chosen retailer and see the discounted price.
3.  **Shipping Quote:** Contact international shipping carriers (like DHL, FedEx, UPS) directly from your purchase location to Hanoi, providing the package weight (2.5kg) and approximate value of the iPhones for an accurate shipping cost.
4.  **Estimated Import Duties & VAT:** You would need to check with a customs broker in Vietnam or the Vietnamese customs authority for the most current and accurate rates for importing mobile phones.

**General components of the total cost will be:**

*   (Price of 2 iPhones - Discount)
*   \+ International Shipping Cost
*   \+ Vietnam Import Duty
*   \+ Vietnam VAT
*   \+ Any potential customs clearance/broker fees

Without these specific details, it's impossible for me to provide a numerical total cost.
```
- **Latency**: 9670ms
- **Tokens**: 1691

#### 🧠 ReAct Agent Response
```text
The total cost for 2 iPhones, including the discount, shipping to Hanoi, and tax in Vietnam, is $1989.02.
```
- **Latency**: 10859ms
- **Tokens**: 3643
- **Steps**: 5

---

## Summary Metrics Comparison

| Case ID | Name | Chatbot Latency | Chatbot Tokens | Agent Latency | Agent Tokens | Agent Steps | Winner |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| TC_01 | Simple Q&A | 1674ms | 65 | 1764ms | 470 | 1 | **Chatbot (Efficiency)** |
| TC_02 | Stock Inquiry | 2346ms | 341 | 2734ms | 926 | 2 | **Agent** |
| TC_03 | Discount Application | 4720ms | 815 | 3779ms | 1010 | 2 | **Agent** |
| TC_04 | Shipping Cost | 8481ms | 1479 | 3355ms | 1074 | 2 | **Agent** |
| TC_05 | Multi-Step Shopping Calculation | 9670ms | 1691 | 10859ms | 3643 | 5 | **Agent** |
