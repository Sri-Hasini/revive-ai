// Fixed, locally bundled Indian Telugu (te-IN) neural voice clips.
// The full reason and any user-entered names remain on screen.
import phrases from './teluguPhrases.json';
const urls=import.meta.glob('../assets/telugu/*.wav',{eager:true,query:'?url',import:'default'});
export function teluguClip(key){
 const text=phrases[key],url=urls['../assets/telugu/'+key+'.wav'];
 return text&&url?{text,url}:null;
}
export function recommendationVoiceKey(result){
 const action=String(result?.recommended_action||'').toLowerCase();
 if(!['reuse','repair','donate','recycle','resale'].includes(action))return 'generic-error';
 const reason=String(result.reason||'');
 const key=reason.includes('Potentially unsafe or damaged material')?'unsafe':action;
 return reason.includes('option is not recommended for this condition')?'rejected-'+key:key;
}
const alerts={
 'Please select a photo first.':'select-photo',
 'Enter the recognized or manual item name.':'item-name',
 'Select the item condition for this category.':'item-condition',
 'No distinguishable item was found. You can enter an item name manually.':'no-item',
 'Geolocation is not supported; enter latitude/longitude manually below.':'location',
 'Enable location or enter valid latitude and longitude.':'location',
 'Location permission denied. Enter coordinates manually below.':'location-denied',
 'No matching OSM locations found at this radius. Try 25–100 km. This is not a list of verified accepting partners.':'no-places',
 'Please log in as a user to request a pickup.':'login',
 'Please log in to send an in-app message.':'login',
 'Sign in before publishing a resale listing.':'login',
 'Sign in to save this item to your account.':'login',
 'Enter an approximate pickup city/area (not your full home address).':'pickup-area',
 'Select an organization on the map, or choose the simulated partner demo.':'pickup-center',
 'Enter price, description and general location.':'resale-details',
 'This item is not considered suitable for resale.':'resale-unsuitable',
 'Password must be at least 8 characters.':'password-length',
 'Passwords do not match.':'password-match',
 'Please accept the Terms.':'terms',
 'Please complete both fields.':'complete-fields',
 'Incorrect email or password.':'wrong-login',
 'Email already registered.':'email-used',
 'Session expired or invalid. Please sign in again.':'session',
 'Session expired. Please sign in again.':'session',
 'This action is not allowed for your role.':'access-denied',
 'Invalid or damaged image.':'bad-photo',
 'Invalid uploaded photo URL.':'bad-photo',
 'Too many requests. Please try again later.':'rate-limit',
 'Item or pickup not found.':'no-record',
 'Listing not found.':'no-record',
 'Pickup not found.':'no-record',
 'Invalid category.':'wrong-category',
 'Invalid category or action.':'wrong-category',
 'Real Gemini photo analysis completed. Confirm the estimated item condition and answers before deciding.':'photo-done',
 'Manual mode available below; it uses your own item details, not automatic photo recognition.':'manual-mode',
};
export function alertVoiceKey(message,kind='error'){
 const s=String(message||'');
 if(alerts[s])return alerts[s];
 if(s.startsWith('Answer mandatory question:'))return 'question';
 if(s.startsWith('Item #')&&s.includes('saved to your account'))return s.includes('confirm reuse')?'reuse-saved':'item-saved';
 if(s.startsWith('Pickup #'))return 'pickup-saved';
 if(s.startsWith('Resale listing #')&&s.includes('saved'))return 'listing-saved';
 // Unknown alerts retain their own localized content; use the clear error
 // clip only when it is an error whose details remain visible.
 return kind==='error'?'generic-error':null;
}
